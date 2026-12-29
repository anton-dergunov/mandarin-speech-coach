"""Scores any system on the test sets. Stages, in this order:

    split      which learners are for development, and what the teachers marked
    items      the sets of read speech; AISHELL-3 is downloaded
    speech     cuts phrases out of YouTube passages and of RAMC (`ramc_stream.py` first)
    captions   which of their texts say what was said (`recognize.py` first)
    hear       one pass of the baseline model over a set, may be stopped and continued
    pitch      the pitch curves of a set
    baselines  the score files of our own systems
    snu        the score file of the ready pinyin model
    score      SYSTEM ... [--half test]; every look at the test half is recorded
    native     SYSTEM ...: how often native speakers are called wrong
    curves     syllables without a pitch curve, and leaps by an octave
    publish    the scores that may be public, into this folder

    nice -n 15 uv run --group experiments python experiments/test-sets/sets_run.py split

A system is a file `scores/<system>.jsonl` with a line for each recording: `id`, and for each
part that it judges (`initial`, `final`, `tone`) a list with a number for each syllable, higher
when it is more likely wrong, or null. `heard_tone` may name the tone it heard.
"""

import argparse
import datetime
import gzip
import json
import time
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import sets_measure as measure
from sets_items import (
    CONFIG,
    HERE,
    OUTPUT,
    SPLIT,
    Item,
    aishell,
    csmsc,
    learners,
    marks_table,
    ompal_marks,
    ompal_natives,
    split_learners,
)

from mandarin_speech_coach import acoustic, audio, pitch, shapes
from mandarin_speech_coach.acoustic import AcousticModel
from mandarin_speech_coach.alignment import Spike, align, best_path
from mandarin_speech_coach.difference import compare
from mandarin_speech_coach.errors import SpeechCoachError
from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase, require_known
from mandarin_speech_coach.pinyin import is_chinese, read
from mandarin_speech_coach.pipeline import syllable_times
from mandarin_speech_coach.tones import say

RESULTS = HERE / "results.json"
ITEMS = OUTPUT / "items"
SCORES = OUTPUT / "scores"
PARTS = measure.PARTS
SEED = CONFIG["seed"]
TONES = (1, 2, 3, 4, 5)

Row = dict[str, Any]


# ---------- files -----------------------------------------------------------------------------


def write_json(path: Path, content: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, ensure_ascii=False, indent=1) + "\n", "utf-8")


def read_rows(path: Path) -> list[Row]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def write_rows(path: Path, rows: Iterable[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = "".join(json.dumps(one, ensure_ascii=False) + "\n" for one in rows)
    path.write_text(lines, "utf-8")


def save(name: str, content: Any) -> None:
    results = json.loads(RESULTS.read_text("utf-8")) if RESULTS.exists() else {}
    results[name] = content
    write_json(RESULTS, results)


def sets() -> list[str]:
    return sorted(path.stem for path in ITEMS.glob("*.json"))


def items_of(*names: str) -> list[Item]:
    return [
        item
        for name in names or sets()
        for item in json.loads((ITEMS / f"{name}.json").read_text())
    ]


# ---------- the sets --------------------------------------------------------------------------


def split() -> None:
    halves = split_learners()
    write_json(SPLIT, halves)
    marked = ompal_marks()
    report: dict[str, Any] = {}
    for part in PARTS:
        every = [marks for one in marked.values() for marks in one["marks"][part]]
        table = [marks for marks in every if len(marks) == 3]  # one mark is missing
        of_half = {
            half: Counter(
                measure.clear(marks)
                for name, one in marked.items()
                if name[:6] in speakers
                for marks in one["marks"][part]
            )
            for half, speakers in halves.items()
        }
        report[part] = {
            "characters": len(every),
            "wrong_by_majority": sum(sum(one) <= 1 for one in table),
            "called_wrong_by": dict(sorted(Counter(3 - sum(one) for one in table).items())),
            "teachers": rounded(measure.agreement(table) | measure.one_teacher(table)),
            "clear": {
                half: {"right": found[False], "wrong": found[True]}
                for half, found in of_half.items()
            },
        }
    save("teachers", report)
    print(json.dumps(report, indent=1))


def make_items() -> None:
    for name, make in (
        ("learners", learners),
        ("ompal-natives", ompal_natives),
        ("csmsc", csmsc),
        ("aishell-3", aishell),
    ):
        found = make()
        write_json(ITEMS / f"{name}.json", found)
        print(name, len(found), "recordings,", len({one["speaker"] for one in found}), "speakers")


def speech() -> None:
    """Cuts phrases out of the longer recordings, and lists them for `recognize.py`."""
    from sets_speech import ramc, readable, youtube

    for name, make in (("youtube", youtube), ("ramc", ramc)):
        if name == "ramc" and not (OUTPUT / "ramc" / "complete").exists():
            print("RAMC: `ramc_stream.py` has not finished")
            continue
        found = [one for one in make() if readable(one)]
        write_json(OUTPUT / "cut" / f"{name}.json", found)
        jobs = [{"id": one["id"], "wav": one["wav"]} for one in found]
        write_json(OUTPUT / "cut" / f"{name}-jobs.json", jobs)


def captions() -> None:
    """Which texts say what was said. Those of RAMC were written by hand and are not changed."""
    from sets_speech import check

    report = {}
    for path in sorted((OUTPUT / "cut").glob("*-jobs.json")):
        name = path.stem.removesuffix("-jobs")
        heard = {
            one: {
                row["id"]: row["text"]
                for row in read_rows(path.with_name(f"{path.stem}-{one}.jsonl"))
            }
            for one in ("whisper", "qwen")
        }
        found = json.loads(path.with_name(f"{name}.json").read_text("utf-8"))
        checked = check(found, heard, correct=name == "youtube")
        write_json(ITEMS / f"{name}.json", checked)
        report[name] = {
            "phrases": len(checked),
            "speakers": len({one["speaker"] for one in checked}),
            "verdicts": dict(Counter(one["caption"] for one in checked).most_common()),
        }
    save("captions", report)
    print(json.dumps(report, indent=1))


# ---------- what the baseline model hears -----------------------------------------------------


class Sounds:
    """Which characters of the vocabulary share an initial, a final or a tone."""

    def __init__(self, model: AcousticModel) -> None:
        self.columns: dict[tuple[str, Any], list[int]] = defaultdict(list)
        for character, token in model.vocabulary.items():
            if len(character) == 1 and is_chinese(character):
                one = read(character)[0]
                for part, sound in self.of(one.initial, one.final, [one.tone]):
                    self.columns[part, sound].append(token)

    @staticmethod
    def of(initial: str, final: str, tones: Iterable[int]) -> list[tuple[str, Any]]:
        return [("initial", initial), ("final", final), *(("tone", one) for one in tones)]


def goodness(
    probabilities: np.ndarray,
    spike: Spike,
    wanted: PhraseSyllable,
    token: int,
    blank: int,
    sounds: Sounds,
) -> dict[str, float]:
    """How little the model believes in each part, in the frames where the syllable must be.

    A blank says that nothing new begins, not that the sound is wrong, so it does not count.
    """
    here = probabilities[spike.start : spike.end]
    something = 1 - here[:, blank] + 1e-9
    result = {}
    tones = {*wanted.spoken, wanted.tone}
    chosen: dict[str, set[int]] = defaultdict(set, {part: {token} for part in PARTS})
    for part, sound in sounds.of(wanted.initial, wanted.final, tones):
        chosen[part].update(sounds.columns[part, sound])
    for part, tokens in (*chosen.items(), ("character", {token})):
        share = here[:, sorted(tokens)].sum(axis=1) / something
        result[part] = round(float(-np.log(np.clip(share.mean(), 1e-6, 1))), 4)
    return result


def hear(names: Sequence[str]) -> None:
    model = acoustic.baseline()
    vocabulary = frozenset(model.vocabulary)
    characters = {token: character for character, token in model.vocabulary.items()}
    sounds = Sounds(model)
    for name in names or sets():
        path = OUTPUT / "heard" / f"{name}.jsonl"
        path.parent.mkdir(exist_ok=True)
        done = {row["id"] for row in read_rows(path)}
        pending = [one for one in items_of(name) if one["id"] not in done]
        started = time.perf_counter()
        with path.open("a", encoding="utf-8") as file:
            for number, item in enumerate(pending, 1):
                row: Row = {"id": item["id"]}
                try:
                    phrase = parse_phrase(item["text"])
                    require_known(phrase, vocabulary)
                    sound = audio.load(item["wav"])
                    found = model.log_probabilities(sound.samples)
                    tokens = [model.vocabulary[one.character] for one in phrase]
                    times = syllable_times(found, [one.character for one in phrase], sound, model)
                    spikes = align(found, tokens, model.blank)
                    probabilities = np.exp(found)
                    row["times"] = [[round(one, 3) for one in time] for time, _ in times]
                    row["goodness"] = [
                        goodness(probabilities, *one, model.blank, sounds)
                        for one in zip(spikes, phrase, tokens, strict=True)
                    ]
                    written = (characters[one] for one in best_path(found, model.blank))
                    row["heard"] = "".join(one for one in written if is_chinese(one))
                except SpeechCoachError as error:
                    row["error"] = str(error)
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
                if number % 200 == 0 or number == len(pending):
                    file.flush()
                    took = time.perf_counter() - started
                    print(f"{name}: {number}/{len(pending)}, {took:.0f} s", flush=True)


def snu(names: Sequence[str]) -> None:
    from sets_snu import CONVERTED, Snu, convert, scores

    if not (CONVERTED / "model.safetensors").exists():
        convert()
    model = Snu()
    path = SCORES / "snu-nia-12.jsonl"
    path.parent.mkdir(exist_ok=True)
    done = {row["id"] for row in read_rows(path)}
    pending = [one for one in items_of(*names) if one["id"] not in done]
    started = time.perf_counter()
    with path.open("a", encoding="utf-8") as file:
        for number, item in enumerate(pending, 1):
            try:
                sound = audio.load(item["wav"])
                row = {"id": item["id"]} | scores(model, sound.samples, parse_phrase(item["text"]))
            except SpeechCoachError as error:
                print(f"{item['id']}: {error}")
                continue
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            if number % 200 == 0 or number == len(pending):
                file.flush()
                took = time.perf_counter() - started
                print(f"snu-nia-12: {number}/{len(pending)}, {took:.0f} s", flush=True)


def heard_rows(*names: str) -> dict[str, Row]:
    return {
        row["id"]: row
        for name in names or sets()
        for row in read_rows(OUTPUT / "heard" / f"{name}.jsonl")
        if "error" not in row
    }


def extract(names: Sequence[str]) -> None:
    for name in names or sets():
        arrays = {}
        for item in items_of(name):
            try:
                sound = audio.load(item["wav"])
            except SpeechCoachError as error:
                print(f"{item['id']}: {error}")
                continue
            track = pitch.extract(sound.samples)
            arrays[item["id"]] = np.stack(
                [track.times + sound.offset, track.hertz, track.confidence]
            ).astype(np.float32)
        (OUTPUT / "pitch").mkdir(exist_ok=True)
        np.savez_compressed(OUTPUT / "pitch" / f"{name}.npz", **arrays)  # type: ignore[arg-type]
        print(name, len(arrays), "tracks", flush=True)


# ---------- our own systems -------------------------------------------------------------------


def difference_scores(item: Item, row: Row) -> Row:
    """Heard against target. A syllable that was not heard at all is wrong in every part."""
    phrase = parse_phrase(item["text"])
    pairs, heard = compare(phrase, say(row["heard"]))
    result: Row = {part: [1.0] * len(phrase) for part in PARTS}
    tones: list[int | None] = [None] * len(phrase)
    for pair in pairs:
        if pair.target is None or pair.heard is None:
            continue
        for part in PARTS:
            result[part][pair.target] = float(part in pair.wrong)
        accepted = [t for t in heard[pair.heard].spoken if t in phrase[pair.target].spoken]
        tones[pair.target] = (accepted or heard[pair.heard].spoken)[0]
    return result | {"heard_tone": tones}


def shape_scores(phrase: list[PhraseSyllable], curves: Sequence[pitch.Curve], by: str) -> Row:
    """How much further away the accepted tones are than the nearest other one."""
    around = shapes.neighbours(
        [one.spoken[0] for one in phrase], [one.break_after for one in phrase]
    )
    scores: list[float | None] = []
    named: list[int | None] = []
    for one, curve, (before, after) in zip(phrase, curves, around, strict=True):
        apart = {}
        for tone in TONES:
            found = pitch.distance(curve.points, shapes.expected(tone, before, after).points)
            if found is not None:
                apart[tone] = found.shape if by == "shape" else found.total
        if not apart:
            scores.append(None)
            named.append(None)
            continue
        accepted = min(apart[tone] for tone in one.spoken)
        other = min(value for tone, value in apart.items() if tone not in one.spoken)
        scores.append(round(accepted - other, 3))
        named.append(min(apart, key=lambda tone: apart[tone]))
    return {"tone": scores, "heard_tone": named}


def baselines() -> None:
    """Every system that needs nothing but what `hear` and `pitch` have stored."""
    written: dict[str, list[Row]] = defaultdict(list)
    about = []
    for name in sets():
        rows = heard_rows(name)
        items = items_of(name)
        with np.load(OUTPUT / "pitch" / f"{name}.npz") as file:
            tracks = {one: pitch.Track(*file[one].astype(float)) for one in file.files}
        by_voice = measure.by_group(items, lambda one: one["voice"])
        voices = {
            voice: pitch.measure_voice([tracks[one["id"]] for one in found if one["id"] in tracks])
            for voice, found in by_voice.items()
        }
        for item in items:
            if (row := rows.get(item["id"])) is None:
                continue
            phrase, same = parse_phrase(item["text"]), {"id": item["id"]}
            written["difference"].append(same | difference_scores(item, row))
            for system, parts in (("goodness", PARTS), ("goodness-character", ["character"] * 3)):
                parted = {
                    part: [one[key] for one in row["goodness"]]
                    for part, key in zip(PARTS, parts, strict=True)
                }
                written[system].append(same | parted)
            track, voice = tracks[item["id"]], voices[item["voice"]]
            assert voice is not None
            semitones = pitch.clean(track, voice)
            curves = pitch.curves(
                track.times, semitones, row["times"], [one.initial for one in phrase]
            )
            for by in ("shape", "both"):
                written[f"shapes-{by}"].append(same | shape_scores(phrase, curves, by))
            inside = []  # before the rule of the library that cuts them off
            for one, (start, end) in zip(phrase, row["times"], strict=True):
                final = pitch.final_start(track.times, semitones, start, end, one.initial)
                here = (track.times >= final) & (track.times <= end)
                inside.append(measure.leaps(semitones[here]))
            speed = round(measure.speed(row["times"]), 2)
            about.append(
                same
                | {"set": item["set"], "speed": speed, "leaps": inside}
                | {"no_curve": [one.reason for one in curves]}
            )
    for system, scored in written.items():
        write_rows(SCORES / f"{system}.jsonl", scored)
        print(system, len(scored), "recordings")
    write_rows(OUTPUT / "about.jsonl", about)


# ---------- the numbers -----------------------------------------------------------------------


def rounded(values: dict[str, float]) -> dict[str, float]:
    return {name: round(value, 4) for name, value in values.items()}


def read_scores(systems: Sequence[str]) -> dict[str, dict[str, Row]]:
    found = {one: {row["id"]: row for row in read_rows(SCORES / f"{one}.jsonl")} for one in systems}
    for name, rows in found.items():
        if not rows:
            raise SystemExit(f"There is no file {SCORES / name}.jsonl")
    return found


def flat(items: Sequence[Item], rows: dict[str, Row], part: str) -> list[Any]:
    return [one for item in items for one in rows[item["id"]][part]]


def cases_of(items: Sequence[Item], rows: dict[str, Row], part: str) -> measure.Cases:
    """The clear cases: all teachers say right, or all say wrong."""
    judged = [
        (score, wrong, item["speaker"])
        for item in items
        for score, marks in zip(rows[item["id"]][part], item["marks"][part], strict=True)
        if (wrong := measure.clear(marks)) is not None
    ]
    return measure.cases(*zip(*judged, strict=True))


def yes_or_no(judged: measure.Cases) -> dict[str, float] | None:
    """A system that only says yes or no has one point, wherever that is."""
    if len(np.unique(judged.scores)) != 2:
        return None
    called = judged.scores == judged.scores.max()
    return rounded(
        {
            "false_alarms": float(called[~judged.wrong].mean()),
            "found": float(called[judged.wrong].mean()),
        }
    )


def beside_a_teacher(
    items: Sequence[Item], rows: dict[str, Row], part: str
) -> tuple[dict[str, Any], np.ndarray]:
    """At the false alarms of each teacher, on the cases in which the two others agree.

    Also returns the mistakes found on each draw of speakers. These cases have about five times as
    many mistakes as the clear ones, so they show smaller differences.
    """
    marks = marks_table(list(items), part)
    scores = flat(items, rows, part)
    speakers = [item["speaker"] for item in items for _ in item["marks"][part]]
    numbers = measure.cases([0.0] * len(speakers), [False] * len(speakers), speakers).speakers
    weights = np.vstack([np.ones(len(speakers)), measure.drawn(numbers, SEED)])
    system, teachers, alarms_allowed = [], [], []
    for teacher in range(3):
        others = [measure.without_teacher(one, teacher) for one in marks]
        at = np.array([number for number, one in enumerate(others) if one is not None])
        wrong = np.array([bool(others[one]) for one in at])
        called = np.array([marks[one][teacher] == 0 for one in at])
        counted = weights[:, at]
        alarms = (counted * (called & ~wrong)).sum(axis=1) / (counted * ~wrong).sum(axis=1)
        teachers.append((counted * (called & wrong)).sum(axis=1) / (counted * wrong).sum(axis=1))
        judged = measure.cases([scores[one] for one in at], list(wrong), [0] * len(at))
        system.append(measure.measure(judged, alarms, counted).found)
        alarms_allowed.append(alarms[0])
    found, teacher_found = np.mean(system, axis=0), np.mean(teachers, axis=0)
    report = {
        "false_alarms_allowed": round(float(np.mean(alarms_allowed)), 4),
        "found": round(float(found[0]), 4),
        "found_interval": measure.interval(found[1:]),
        "teacher_finds_more": round(float(teacher_found[0] - found[0]), 4),
        "teacher_finds_more_interval": measure.interval((teacher_found - found)[1:]),
    }
    return report, found[1:]


def score(systems: Sequence[str], half: str) -> None:
    files = read_scores(systems)
    everyone = [one for one in items_of("learners") if all(one["id"] in f for f in files.values())]
    items = {
        name: [one for one in everyone if one["half"] == name] for name in ("development", half)
    }
    report: dict[str, Any] = {
        "date": datetime.date.today().isoformat(),
        "sentences": len(items[half]),
        "one_teacher": {
            part: rounded(measure.one_teacher(marks_table(items[half], part))) for part in PARTS
        },
        "systems": {},
    }
    kept: dict[tuple[str, str], np.ndarray] = {}
    for system, rows in files.items():
        parts: dict[str, Any] = {}
        for part in PARTS:
            if part not in next(iter(rows.values())):
                continue
            limit = CONFIG["marks"]["false_alarms"][part]
            judged = cases_of(items[half], rows, part)
            point = measure.measure(judged, limit)
            draws = measure.measure(judged, limit, measure.drawn(judged.speakers, SEED))
            beside, on_draws = beside_a_teacher(items[half], rows, part)
            kept[system, part] = draws.found
            kept[system, f"{part}, two teachers agree"] = on_draws
            threshold = measure.measure(
                cases_of(items["development"], rows, part), limit
            ).threshold[0]
            parts[part] = {
                "right": int(np.sum(~judged.wrong)),
                "wrong": int(np.sum(judged.wrong)),
                "found": round(float(point.found[0]), 4),
                "found_interval": measure.interval(draws.found),
                "area": round(float(point.area[0]), 4),
                "area_interval": measure.interval(draws.area),
                "beside_a_teacher": beside,
                "yes_or_no": yes_or_no(judged),
                "no_answer": round(float(np.mean(judged.scores == measure.NO_ANSWER)), 4),
                "at_the_development_threshold": at_threshold(
                    items[half], rows, part, float(threshold)
                ),
                "per_learner": per_learner(items[half], rows, part, float(threshold)),
            }
        report["systems"][system] = parts
    report["differences"] = differences(kept)
    name = f"learners_{half}"
    if half == "test":  # every look at the test half stays on record
        results = json.loads(RESULTS.read_text("utf-8"))
        report = {"looks": [*results.get(name, {}).get("looks", []), report]}
    save(name, report)
    show(report["looks"][-1] if half == "test" else report)


def at_threshold(
    items: Sequence[Item], rows: dict[str, Row], part: str, threshold: float
) -> dict[str, Any]:
    """What an app would do that has only seen the development half."""
    called = [one is not None and one >= threshold for one in flat(items, rows, part)]
    if not np.isfinite(threshold):
        called = [False] * len(called)
    groups: dict[int, list[bool]] = defaultdict(list)
    for marks, one in zip(marks_table(list(items), part), called, strict=True):
        groups[3 - sum(marks)].append(one)
    return {
        "threshold": round(threshold, 4) if np.isfinite(threshold) else None,
        "called_wrong_if_so_many_teachers_do": {
            str(number): round(float(np.mean(groups[number])), 4) for number in sorted(groups)
        },
    }


def per_learner(
    items: Sequence[Item], rows: dict[str, Row], part: str, threshold: float
) -> dict[str, dict[str, int]]:
    """An average hides a voice for which the app is useless."""
    result = {}
    for speaker, own in sorted(measure.by_group(items, lambda one: one["speaker"]).items()):
        judged = cases_of(own, rows, part)
        called = (judged.scores >= threshold) & np.isfinite(threshold)
        right, wrong = ~judged.wrong, judged.wrong
        result[str(speaker)] = {
            "right": int(right.sum()),
            "called_wrong": int(called[right].sum()),
            "wrong": int(wrong.sum()),
            "found": int(called[wrong].sum()),
        }
    return result


def differences(kept: dict[tuple[str, str], np.ndarray]) -> dict[str, Any]:
    """Of the mistakes found, on the same draws of speakers. Positive: the first finds more."""
    result: dict[str, Any] = {}
    for (one, part), found in kept.items():
        for (other, same), less in kept.items():
            if part == same and one != other and np.nanmean(found) > np.nanmean(less):
                result[f"{part}: {one} - {other}"] = {
                    "mean": round(float(np.nanmean(found - less)), 4),
                    "interval": measure.interval(found - less),
                }
    return result


# ---------- native speech ---------------------------------------------------------------------

SPEEDS = (4.0, 5.0, 6.0)
LENGTHS = (5, 10, 20)


def bin_of(value: float, borders: Sequence[float]) -> str:
    """``5`` up to and with 5, ``over 20`` beyond the last."""
    for border in borders:
        if value <= border:
            return f"up to {border:g}"
    return f"over {borders[-1]:g}"


def native(systems: Sequence[str]) -> None:
    """How often correct speech is called wrong, at the thresholds of the development half."""
    files = read_scores(systems)
    about = {row["id"]: row for row in read_rows(OUTPUT / "about.jsonl")}
    development = [
        one
        for one in items_of("learners")
        if one["half"] == "development" and all(one["id"] in found for found in files.values())
    ]
    names = [name for name in sets() if name != "learners"]
    items = [one for one in items_of(*names) if all(one["id"] in f for f in files.values())]
    report: dict[str, Any] = {"recordings": len(items), "systems": {}}
    for system, rows in files.items():
        parts: dict[str, Any] = {}
        for part in PARTS:
            if part not in next(iter(rows.values())):
                continue
            limit = CONFIG["marks"]["false_alarms"][part]
            threshold = measure.measure(cases_of(development, rows, part), limit).threshold[0]
            if not np.isfinite(threshold):  # it only says yes or no: take it at its word
                threshold = 1.0
            sounds = [
                {
                    "wrong": value is not None and value >= threshold,
                    "speaker": item["speaker"],
                    "groups": groups_of(item, about[item["id"]], syllable, at),
                }
                for item in items
                for at, (value, syllable) in enumerate(
                    zip(rows[item["id"]][part], parse_phrase(item["text"]), strict=True)
                )
            ]
            groups: dict[str, list[Row]] = defaultdict(list)
            for one in sounds:
                for group in one["groups"]:
                    groups[group].append(one)
            parts[part] = {name: alarms(found) for name, found in sorted(groups.items())}
        parts["third_as_second"] = third_as_second(items, rows)
        report["systems"][system] = parts
    save("native", report)
    for system, parts in report["systems"].items():
        for part, groups_found in parts.items():
            for name, one in groups_found.items():
                if part == "third_as_second" or name.count(":") == 0:
                    print(f"{system:20} {part:16} {name:34} {one}")


def groups_of(item: Item, about: Row, syllable: PhraseSyllable, at: int) -> list[str]:
    name = item["set"]
    groups = [f"{name}, {item['caption']}"] if "caption" in item else []
    groups += [name, f"{name}: {bin_of(about['speed'], SPEEDS)} a second"]
    groups.append(f"{name}: {bin_of(len(item['text']), LENGTHS)} syllables")
    groups += [f"{name}: {item[key]}" for key in ("sex", "group") if key in item]
    if "labelled" in item and item["labelled"][at] in syllable.spoken:
        groups.append(f"{name}: tone as labelled")
    return groups


def alarms(sounds: Sequence[Row]) -> dict[str, Any]:
    called = [one["wrong"] for one in sounds]
    speakers = [one["speaker"] for one in sounds]
    return {
        "syllables": len(called),
        "speakers": len(set(speakers)),
        "called_wrong": round(float(np.mean(called)), 4),
        "interval": measure.share_interval(called, speakers, SEED),
    }


def third_as_second(items: Sequence[Item], rows: dict[str, Row]) -> dict[str, Any]:
    found: dict[str, list[tuple[bool, str]]] = defaultdict(list)
    for item in items:
        if "heard_tone" not in rows[item["id"]] or item.get("caption") == "unclear":
            continue
        phrase = parse_phrase(item["text"])
        for at, (one, tone) in enumerate(zip(phrase, rows[item["id"]]["heard_tone"], strict=True)):
            labelled = item["labelled"][at] if "labelled" in item else 3
            if one.spoken != (3,) or labelled != 3 or tone is None:
                continue
            place = "at the end" if one.break_after or at == len(phrase) - 1 else "inside"
            found[f"{item['set']}, {place}"].append((tone == 2, item["speaker"]))
    return {
        name: alarms([{"wrong": hit, "speaker": speaker} for hit, speaker in hits])
        for name, hits in sorted(found.items())
    }


def curves() -> None:
    """Syllables without a pitch curve, and leaps of about an octave."""
    texts = {item["id"]: item for item in items_of()}
    report: dict[str, Any] = {}
    by_learner: dict[str, list[bool]] = defaultdict(list)
    for name, rows in measure.by_group(
        read_rows(OUTPUT / "about.jsonl"), lambda one: one["set"]
    ).items():
        missing, thirds, reasons, leaping = [], [], Counter[str](), []
        for row in rows:
            phrase = parse_phrase(texts[row["id"]]["text"])
            for one, reason, leap in zip(phrase, row["no_curve"], row["leaps"], strict=True):
                missing.append(reason is not None)
                if one.spoken == (3,):
                    thirds.append(reason is not None)
                if reason:
                    reasons[reason] += 1
                else:
                    leaping.append(leap > 0)
                if name == "learners":
                    by_learner[texts[row["id"]]["speaker"]].append(reason is not None)
        report[str(name)] = {
            "syllables": len(missing),
            "no_curve": round(float(np.mean(missing)), 4),
            "no_curve_of_third_tones": round(float(np.mean(thirds)), 4),
            "reasons": dict(reasons.most_common()),
            "with_a_leap_per_1000": round(float(np.mean(leaping)) * 1000, 2),
        }
    report["no_curve_per_learner"] = {
        name: round(float(np.mean(found)), 4) for name, found in sorted(by_learner.items())
    }
    save("curves", report)
    print(json.dumps(report, indent=1, ensure_ascii=False))


def publish() -> None:
    """What may be public: scores for OMPAL (CC BY 4.0) and AISHELL-3 (Apache 2.0), and names."""
    public = {one["id"] for one in items_of("learners", "ompal-natives", "aishell-3")}
    folder = HERE / "scores"
    folder.mkdir(exist_ok=True)
    for path in sorted(SCORES.glob("*.jsonl")):
        rows = [row for row in read_rows(path) if row["id"] in public]
        lines = "".join(json.dumps(one, separators=(",", ":")) + "\n" for one in rows)
        # Without a date inside, the same scores give the same file.
        (folder / f"{path.name}.gz").write_bytes(gzip.compress(lines.encode(), mtime=0))
    write_json(
        HERE / "reserved.json",
        {
            "aishell-3": sorted({one["speaker"] for one in items_of("aishell-3")}),
            "youtube": {
                channel: sorted({one["speaker"] for one in found})
                for channel, found in sorted(
                    measure.by_group(items_of("youtube"), lambda one: one["channel"]).items()
                )
            },
        },
    )


# ---------- on the screen ---------------------------------------------------------------------


def show(report: Row) -> None:
    for part in PARTS:
        teacher = report["one_teacher"][part]
        print(
            f"\n{part}: one teacher finds {teacher['found']:.1%} at {teacher['false_alarms']:.1%}"
        )
        for system, parts in report["systems"].items():
            if part in parts:
                one = parts[part]
                low, high = one["found_interval"]
                print(
                    f"  {system:20} finds {one['found']:6.1%} ({low:.0%} to {high:.0%})"
                    f"  area {one['area']:.3f}  like a teacher {one['beside_a_teacher']['found']:.1%}"
                    f"  no answer {one['no_answer']:.1%}  of {one['wrong']}"
                )
                if own := one["yes_or_no"]:
                    print(f"{'':24}its own point: {own['found']:.1%} at {own['false_alarms']:.1%}")


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    stages = parser.add_subparsers(dest="stage", required=True)
    stages.add_parser("split")
    stages.add_parser("items")
    for name in ("hear", "pitch", "snu"):
        stages.add_parser(name).add_argument("sets", nargs="*")
    stages.add_parser("baselines")
    stages.add_parser("curves")
    stages.add_parser("speech")
    stages.add_parser("captions")
    stages.add_parser("publish")
    stages.add_parser("native").add_argument("systems", nargs="+")
    scoring = stages.add_parser("score")
    scoring.add_argument("systems", nargs="+")
    scoring.add_argument("--half", choices=("development", "test"), default="development")
    options = parser.parse_args(arguments)
    if options.stage in ("hear", "pitch", "snu"):
        {"hear": hear, "pitch": extract, "snu": snu}[options.stage](options.sets)
    elif options.stage == "score":
        score(options.systems, options.half)
    elif options.stage == "native":
        native(options.systems)
    else:
        {
            "split": split,
            "items": make_items,
            "speech": speech,
            "captions": captions,
            "baselines": baselines,
            "curves": curves,
            "publish": publish,
        }[options.stage]()


if __name__ == "__main__":
    main()
