"""How well does pitch say which tone was spoken? Stages, in this order:

    fetch      2,400 sentences of AISHELL-3 and 82 of OMPAL (about 1 GB); CSMSC must be there,
               from `experiments/alignment/run.py corpus` and `sample`
    align      when each syllable was said, with the library
    extract    --extractor swift | praat; may run beside `align`
    shapes     the average curves from AISHELL-3, by each extractor
    choose     extractor, start of the final, time warping: the rules of config.json
    package    write the shapes of the winner into the library
    final      the baseline, on sentences that nothing was chosen on; refuses to run twice
    afterwards what the final run made us ask
    pictures   20 sentences with failures

    nice -n 15 uv run --group experiments python experiments/pitch/pitch_run.py fetch

Everything but results.json stays in data/experiments/pitch/.
"""

import argparse
import json
import random
import sys
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tests")]

import pitch_measure as measure  # noqa: E402

from mandarin_speech_coach import acoustic, audio, pitch, shapes  # noqa: E402
from mandarin_speech_coach.errors import SpeechCoachError  # noqa: E402
from mandarin_speech_coach.phrase import parse_phrase  # noqa: E402
from mandarin_speech_coach.pinyin import is_chinese, syllable  # noqa: E402
from mandarin_speech_coach.pipeline import analyze, syllable_times  # noqa: E402
from mandarin_speech_coach.pitch import measure_voice  # noqa: E402
from mandarin_speech_coach.plotting import save_picture  # noqa: E402

OUTPUT = ROOT / "data" / "experiments" / "pitch"
ALIGNMENT = ROOT / "data" / "experiments" / "alignment"
SHAPES = ROOT / "src" / "mandarin_speech_coach" / "data" / "shapes.json"
CONFIG: dict[str, Any] = json.loads((HERE / "config.json").read_text("utf-8"))
SETS = ("shapes", "choose", "csmsc", "ompal")

Item = dict[str, Any]
Row = dict[str, Any]


# ---------- data ------------------------------------------------------------------------------


def fetch_aishell(name: str) -> str:
    """One file of AISHELL-3, downloaded if it is not there yet."""
    from huggingface_hub import hf_hub_download

    config = CONFIG["aishell3"]
    return hf_hub_download(
        config["repository"],
        name,
        repo_type="dataset",
        revision=config["revision"],
        local_dir=OUTPUT / "aishell3",
    )


def usable_sentences() -> tuple[dict[str, str], dict[str, list[Item]]]:
    """The sex of every speaker, and all sentences of the training part that fit the rules."""
    gender = {}
    for line in Path(fetch_aishell("spk-info.txt")).read_text("utf-8").splitlines():
        if line.startswith("SSB"):
            speaker, _, sex, _ = line.split("\t")
            gender[speaker] = sex.strip()
    vocabulary = frozenset(acoustic.baseline().vocabulary)
    usable: dict[str, list[Item]] = defaultdict(list)
    labels = Path(fetch_aishell("train/label_train-set.txt")).read_text("utf-8")
    for line in labels.splitlines():
        if not line.startswith("SSB"):
            continue
        name, sounds, text = line.split("|")
        marks = sounds.split()
        # Written wide, `de5$` or `de5 $`: every mark apart.
        marks = " ".join(marks).replace("$", " $ ").replace("%", " % ").split()
        read: list[Any] = []
        breaks: list[bool] = []
        for mark in marks:
            if mark == "$":
                if breaks:
                    breaks[-1] = True
            elif mark != "%":
                read.append(mark)
                breaks.append(False)
        characters = [one for one in text if is_chinese(one)]
        if not 4 <= len(read) <= 25 or len(read) != len(characters):
            continue
        if not all(one[-1] in "12345" and len(one) > 1 for one in read):
            continue
        if any(not (is_chinese(one) or one in "%$ ") for one in text):
            continue
        if not vocabulary >= set(characters):
            continue
        breaks[-1] = True
        parts = [
            syllable(character, one.replace("v", "ü"))
            for character, one in zip(characters, read, strict=True)
        ]
        usable[name[:7]].append(
            {
                "id": name,
                "set": "shapes",
                "speaker": name[:7],
                "text": "".join(characters),
                "tones": [one.tone for one in parts],
                "initials": [one.initial for one in parts],
                "pinyin": [one.pinyin for one in parts],
                "breaks": breaks,
            }
        )
    return gender, usable


def aishell_items() -> list[Item]:
    config = CONFIG["aishell3"]
    gender, usable = usable_sentences()
    draw = random.Random(CONFIG["seed"])
    items = []
    for sex, wanted in (("female", config["women"]), ("male", config["men"])):
        speakers = sorted(
            one
            for one, found in usable.items()
            if gender[one] == sex and len(found) >= config["sentences_each"]
        )
        print(f"AISHELL-3: {len(speakers)} speakers to choose from, {sex}")
        for speaker in sorted(draw.sample(speakers, wanted)):
            found = sorted(usable[speaker], key=lambda one: one["id"])
            items += [one | {"sex": sex} for one in draw.sample(found, config["sentences_each"])]

    started = time.perf_counter()
    with ThreadPoolExecutor(16) as pool:
        paths = pool.map(
            fetch_aishell, [f"train/wav/{one['speaker']}/{one['id']}.wav" for one in items]
        )
        for number, (item, path) in enumerate(zip(items, paths, strict=True), 1):
            item["wav"] = path
            if number % 200 == 0:
                print(f"{number}/{len(items)}, {time.perf_counter() - started:.0f} s", flush=True)
    return items


def csmsc_items() -> list[Item]:
    known = {
        row["id"]
        for row in map(json.loads, (ALIGNMENT / "ours.jsonl").read_text("utf-8").splitlines())
        if "times" in row
    }
    items = read_json(ALIGNMENT / "items.json")
    # Hand-checked times need no aligner, so here every sentence can be used.
    chosen = [one for one in items if one["set"] == "choose"]
    reporting = [one for one in items if one["set"] == "report" and one["id"] in known]
    final = random.Random(CONFIG["seed"]).sample(reporting, 300)
    result = []
    for name, part in (("choose", chosen), ("csmsc", final)):
        print(f"CSMSC, {name}: {len(part)} sentences")
        for one in part:
            result.append(
                {
                    "id": one["id"],
                    "set": name,
                    "speaker": "csmsc",
                    "text": one["text"],
                    "tones": [int(label[-1]) for label in one["labels"]],
                    "initials": one["initials"],
                    "breaks": breaks_in(one["text"]),
                    "truth": one["truth"],
                    "finals": one["finals"],
                    "wav": str(ALIGNMENT / "recordings" / one["wav"]),
                }
            )
    return result


def ompal_items() -> list[Item]:
    from opencc import OpenCC

    base = "https://raw.githubusercontent.com/phantomhsieh/OMPAL-corpus"
    base += f"/{CONFIG['ompal']['revision']}"
    folder = OUTPUT / "ompal"
    folder.mkdir(parents=True, exist_ok=True)

    def fetch(remote: str) -> Path:
        path = folder / Path(remote).name
        if not path.exists():
            with urllib.request.urlopen(f"{base}/{remote}", timeout=60) as answer:
                path.write_bytes(answer.read())
        return path

    simplified = OpenCC("tw2s")
    vocabulary = frozenset(acoustic.baseline().vocabulary)
    items = []
    left_out = []
    for name, scores in json.loads(fetch("native_scores.json").read_text("utf-8")).items():
        text = simplified.convert(scores["text"])
        phrase = parse_phrase(text)
        right = [word["tone"] == 1 for word in scores["words"]]
        # In 00100217 and 00100218 the scores belong to another text or are shifted.
        shifted = sum(len("".join(word["text"])) != 1 for word in scores["words"]) > 1
        if shifted or len(right) != len(phrase):
            left_out.append(f"{name}: scores do not fit")
            continue
        if not vocabulary >= {one.character for one in phrase}:
            left_out.append(f"{name}: unknown character")
            continue
        items.append(
            {
                "id": name,
                "set": "ompal",
                "speaker": name[:6],
                "text": text,
                "tones": [one.spoken[0] for one in phrase],
                "initials": [one.initial for one in phrase],
                "breaks": breaks_in(text),
                # The teachers heard no mistake, and our rules leave no doubt about the tone.
                "certain": [
                    good and len(one.spoken) == 1 for good, one in zip(right, phrase, strict=True)
                ],
                "wav": str(fetch(f"wav/SPEAKER{name[1:6]}/{name}.wav")),
            }
        )
    print(f"OMPAL: {len(items)} native sentences; left out {left_out}")
    return items


def breaks_in(text: str) -> list[bool]:
    found = [one.break_after for one in parse_phrase(text)]
    found[-1] = True
    return found


def fetch() -> None:
    items = [*csmsc_items(), *ompal_items(), *aishell_items()]
    write_json(OUTPUT / "items.json", items)


# ---------- times and pitch -------------------------------------------------------------------


def align() -> None:
    path = OUTPUT / "times.jsonl"
    done = {row["id"] for row in read_rows(path)} if path.exists() else set()
    pending = [one for one in read_json(OUTPUT / "items.json") if one["id"] not in done]
    model = acoustic.baseline()
    vocabulary = frozenset(model.vocabulary)
    started = time.perf_counter()
    with path.open("a", encoding="utf-8") as file:
        for number, item in enumerate(pending, 1):
            row: Row = {"id": item["id"]}
            try:
                sound = audio.load(item["wav"])
                characters = [one for one in item["text"] if is_chinese(one)]
                if not vocabulary >= set(characters):
                    raise SpeechCoachError("unknown character")
                found = syllable_times(
                    model.log_probabilities(sound.samples), characters, sound, model
                )
                row["times"] = [[round(one, 4) for one in time] for time, _ in found]
            except SpeechCoachError as error:
                row["error"] = str(error)
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            if number % 200 == 0 or number == len(pending):
                took = time.perf_counter() - started
                print(f"{number}/{len(pending)}, {took:.0f} s", flush=True)


def extract(name: str) -> None:
    items = read_json(OUTPUT / "items.json")
    arrays = {}
    for number, item in enumerate(items, 1):
        sound = audio.load(item["wav"])
        track = measure.EXTRACTORS[name](sound.samples)
        arrays[item["id"]] = np.stack(
            [track.times + sound.offset, track.hertz, track.confidence]
        ).astype(np.float32)
        if number % 500 == 0 or number == len(items):
            print(f"{name}: {number}/{len(items)}", flush=True)
    np.savez_compressed(OUTPUT / f"{name}.npz", **arrays)  # type: ignore[arg-type]


def speed(items: list[Item]) -> dict[str, float]:
    """Milliseconds for a second of sound, on 50 sentences, with nothing else running."""
    sounds = [audio.load(one["wav"]).samples for one in items[:50]]
    result = {}
    for name, extractor in measure.EXTRACTORS.items():
        extractor(sounds[0])  # loads it
        started = time.perf_counter()
        for one in sounds:
            extractor(one)
        took = time.perf_counter() - started
        length = sum(one.size for one in sounds) / audio.SAMPLE_RATE
        result[name] = round(took / length * 1000, 2)
    return result


def read_tracks(extractor: str) -> dict[str, pitch.Track]:
    with np.load(OUTPUT / f"{extractor}.npz") as file:
        return {name: pitch.Track(*file[name].astype(float)) for name in file.files}


# ---------- curves ----------------------------------------------------------------------------


def rows_of(
    items: list[Item],
    tracks: dict[str, pitch.Track],
    times: dict[str, Any],
    borders: str = "ours",
    alone: bool = False,
    onset: bool = True,
) -> tuple[list[Row], dict[str, int]]:
    """Every syllable that has a curve, and why the others have none.

    ``borders``: ``ours``, or ``truth`` for hand-checked ones. ``alone``: the voice is measured
    on this recording only. ``onset``: the final begins with the voice.
    """
    by_speaker = defaultdict(list)
    for item in items:
        by_speaker[item["speaker"]].append(tracks[item["id"]])
    voices = {name: pitch.measure_voice(found) for name, found in by_speaker.items()}
    rows: list[Row] = []
    reasons: dict[str, int] = defaultdict(int)
    for item in items:
        track = tracks[item["id"]]
        voice = pitch.measure_voice([track]) if alone else voices[item["speaker"]]
        assert voice is not None
        semitones = pitch.clean(track, voice)
        if borders == "truth":
            found = [
                pitch.curve(track.times, semitones, final, end)
                for final, (_, end) in zip(item["finals"], item["truth"], strict=True)
            ]
        elif (syllables := times[item["id"]]) is None:
            reasons["sentence not aligned"] += len(item["tones"])
            continue
        elif onset:
            found = pitch.curves(track.times, semitones, syllables, item["initials"])
        else:
            found = [
                pitch.curve(track.times, semitones, usual_start(start, end, initial), end)
                for (start, end), initial in zip(syllables, item["initials"], strict=True)
            ]
        around = shapes.neighbours(item["tones"], item["breaks"])
        for number, (one, (before, after)) in enumerate(zip(found, around, strict=True)):
            if one.points is None:
                reasons[one.reason or ""] += 1
                continue
            rows.append(
                {
                    "id": item["id"],
                    "position": number,
                    "tone": item["tones"][number],
                    "before": before,
                    "after": after,
                    "points": [np.nan if p is None else p for p in one.points],
                    "certain": item.get("certain", [True] * len(found))[number],
                }
            )
    return rows, dict(reasons)


def usual_start(start: float, end: float, initial: str) -> float:
    if not initial:
        return start
    return min(start + pitch.USUAL_INITIAL_SECONDS[initial], (start + end) / 2)


def load(*names: str) -> tuple[dict[str, list[Item]], dict[str, Any]]:
    items = read_json(OUTPUT / "items.json")
    times = {row["id"]: row.get("times") for row in read_rows(OUTPUT / "times.jsonl")}
    return {name: [one for one in items if one["set"] == name] for name in names}, times


def make_shapes() -> None:
    sets, times = load("shapes")
    needed = CONFIG["shapes"]["examples_needed"]
    for name in measure.EXTRACTORS:
        rows, reasons = rows_of(sets["shapes"], read_tracks(name), times)
        found = measure.average_shapes(rows, needed)
        write_json(OUTPUT / f"shapes-{name}.json", found)
        print(name, len(rows), "curves,", len(found), "shapes, without a curve:", reasons)


def table_of(extractor: str) -> dict[str, shapes.Shape]:
    return measure.as_table(read_json(OUTPUT / f"shapes-{extractor}.json"))


# ---------- the questions ---------------------------------------------------------------------


def choose() -> None:
    rules = CONFIG["rules"]
    sets, times = load("choose", "shapes")
    items = sets["choose"]
    result: dict[str, Any] = {
        "ms_per_second_of_sound": speed(items),
        "extractors": {},
    }
    kept = {}
    for name in measure.EXTRACTORS:
        tracks, table = read_tracks(name), table_of(name)
        rows, reasons = rows_of(items, tracks, times, "truth")
        kept[name] = rows
        artificial = measure.artificial(name, CONFIG["artificial"], CONFIG["seed"])
        frames = sum(one["frames"] for one in artificial)
        answers = measure.nearest(rows, table)
        thirds = [t for one in items for t in one["tones"]].count(3)
        result["extractors"][name] = {
            "named": round(measure.share(rows, answers), 4),
            "interval": measure.interval(rows, answers, CONFIG["seed"]),
            "curves": len(rows),
            "without_a_curve": reasons,
            "third_tones_with_a_curve": round(sum(row["tone"] == 3 for row in rows) / thirds, 4),
            "jumps_per_1000_syllables": round(jumps(rows) / len(rows) * 1000, 1),
            "artificial": {
                "frames": frames,
                "voiced": round(sum(one["voiced"] for one in artificial) / frames, 4),
                "hits": round(sum(one["hits"] for one in artificial) / frames, 4),
                "hits_by_contour": by(artificial, "contour"),
                "hits_by_noise_db": by(artificial, "noise_db"),
            },
        }
    # The same syllables for both, so that a missing curve is no advantage.
    both = set.intersection(*({(r["id"], r["position"]) for r in rows} for rows in kept.values()))
    for name, rows in kept.items():
        same = [r for r in rows if (r["id"], r["position"]) in both]
        named = measure.share(same, measure.nearest(same, table_of(name)))
        result["extractors"][name]["named_on_the_same_syllables"] = round(named, 4)
    gain = result["extractors"]["praat"]["named"] - result["extractors"]["swift"]["named"]
    praat_better = gain >= 0.01 and (
        result["extractors"]["praat"]["artificial"]["hits"]
        >= result["extractors"]["swift"]["artificial"]["hits"] - 0.02
    )
    winner = "praat" if praat_better else "swift"
    result["extractor"] = {"praat_minus_swift": round(gain, 4), "winner": winner}

    tracks, table = read_tracks(winner), table_of(winner)
    result["final_start"] = final_starts(items, tracks, times) | {"rule": rules["final_start"]}
    rows = kept[winner]
    by_kind = {
        kind: round(measure.share(rows, measure.nearest(rows, table, kind)), 4)
        for kind in ("both", "height", "shape", "warped", "both, shape warped")
    }
    result["distances"] = by_kind
    result["time_warping"] = {
        "gain_on_whole_curves": round(by_kind["warped"] - by_kind["both"], 4),
        "gain_with_height_and_shape_apart": round(
            by_kind["both, shape warped"] - by_kind["both"], 4
        ),
        "used": by_kind["both, shape warped"] - by_kind["both"] >= 0.01,
    }
    result["one_phrase"] = one_phrase(sets["shapes"], tracks)
    result["range"] = [
        widths(sets, tracks, times, lower) for lower in (0.75, 0.65, 0.55, 0.45, 0.35)
    ]
    save("choose", result)


def widths(sets: dict[str, list[Item]], tracks: Any, times: Any, lower: float) -> dict[str, Any]:
    """Other lower limits of the speaker's range, measured on one sentence alone as in the app."""
    usual = pitch.BELOW_QUARTILE
    pitch.BELOW_QUARTILE = lower
    result: dict[str, Any] = {"of_the_first_quartile": lower}
    own, _ = rows_of(sets["shapes"], tracks, times)
    table = measure.as_table(measure.average_shapes(own, CONFIG["shapes"]["examples_needed"]))
    for name, borders in (("choose", "truth"), ("shapes", "ours")):
        items = sets[name]
        rows, _ = rows_of(items, tracks, times, borders, alone=True)
        ends = [
            tone == 3 and at_break
            for one in items
            for tone, at_break in zip(one["tones"], one["breaks"], strict=True)
        ]
        found = [row for row in rows if row["tone"] == 3 and row["after"] is None]
        result[name] = {
            "third_tones_before_a_break": sum(ends),
            "with_a_curve": round(len(found) / sum(ends), 3),
            "jumps_per_1000_syllables": round(jumps(rows) / len(rows) * 1000, 1),
            "named_by_shape": round(measure.share(rows, measure.nearest(rows, table, "shape")), 3),
        }
    pitch.BELOW_QUARTILE = usual
    return result


def jumps(rows: list[Row]) -> int:
    """Syllables whose curve leaps by more than 6 semitones between neighbouring points."""
    points = np.array([row["points"] for row in rows])
    return int((np.nanmax(np.abs(np.diff(points, axis=1)), axis=1) > 6).sum())


def by(rows: list[Row], name: str) -> dict[str, float]:
    groups: dict[Any, list[Row]] = defaultdict(list)
    for row in rows:
        groups[row[name]].append(row)
    return {
        str(one): round(sum(r["hits"] for r in found) / sum(r["frames"] for r in found), 4)
        for one, found in groups.items()
    }


def final_starts(items: list[Item], tracks: dict[str, pitch.Track], times: Any) -> dict[str, Any]:
    """Against the hand-checked starts of the finals, for syllables with an initial."""
    errors: dict[str, list[float]] = {"usual_lengths": [], "onset_of_the_voice": []}
    for item in items:
        if times[item["id"]] is None:
            continue
        track = tracks[item["id"]]
        voice = pitch.measure_voice([track])
        assert voice is not None
        semitones = pitch.clean(track, voice)
        for (start, end), initial, truth in zip(
            times[item["id"]], item["initials"], item["finals"], strict=True
        ):
            if initial:
                found = pitch.final_start(track.times, semitones, start, end, initial)
                errors["onset_of_the_voice"].append(found - truth)
                errors["usual_lengths"].append(usual_start(start, end, initial) - truth)
    result: dict[str, Any] = {"syllables": len(errors["usual_lengths"])}
    for name, late in errors.items():
        size = np.abs(late)
        result[name] = {
            "within_50_ms": round(float((size <= 0.05).mean()), 4),
            "median_ms": round(float(np.median(size)) * 1000, 1),
            "signed_median_ms": round(float(np.median(late)) * 1000, 1),
        }
    return result


def one_phrase(items: list[Item], tracks: dict[str, pitch.Track]) -> dict[str, Any]:
    """How far the median of one phrase is from that of all from the same speaker."""
    by_speaker = defaultdict(list)
    for item in items:
        by_speaker[item["speaker"]].append(item)
    groups: dict[str, list[float]] = defaultdict(list)
    for found in by_speaker.values():
        all_of_them = pitch.measure_voice([tracks[one["id"]] for one in found])
        assert all_of_them is not None
        for one in found:
            alone = pitch.measure_voice([tracks[one["id"]]])
            assert alone is not None
            apart = abs(12 * np.log2(alone.median / all_of_them.median))
            length = len(one["tones"])
            groups["4-7" if length <= 7 else "8-12" if length <= 12 else "13-25"].append(apart)
            groups["all"].append(apart)
    return {
        name: {
            "phrases": len(found),
            "median_semitones": round(float(np.median(found)), 2),
            "p90_semitones": round(float(np.percentile(found, 90)), 2),
        }
        for name, found in groups.items()
    }


def package() -> None:
    """The shapes for the library, with where they come from."""
    winner = read_json(HERE / "results.json")["choose"]["extractor"]["winner"]
    sets, _ = load("shapes")
    payload = {
        "source": "Average pitch of AISHELL-3 (https://www.openslr.org/93, Apache 2.0), "
        "made by experiments/pitch",
        "revision": CONFIG["aishell3"]["revision"],
        "extractor": winner,
        "speakers": sorted({one["speaker"] for one in sets["shapes"]}),
        "unit": "semitones above the speaker's median",
        "names": "tone before, tone, tone after; - is a break, * is anything, 5 is neutral",
    }
    head = json.dumps(payload, ensure_ascii=False, indent=1)[:-2]
    found = read_json(OUTPUT / f"shapes-{winner}.json")
    lines = ",\n".join(f"  {json.dumps(name)}: {json.dumps(one)}" for name, one in found.items())
    SHAPES.write_text(f'{head},\n "shapes": {{\n{lines}\n }}\n}}\n', encoding="utf-8")
    print(len(found), "shapes,", SHAPES.stat().st_size // 1024, "KB")


def group(rows: list[Row], answers: list[int], *kinds: tuple[int, bool]) -> dict[str, Any]:
    """The share of these tones, each inside a phrase or before a break, that was named right."""
    kept = [
        (row["tone"], answer)
        for row, answer in zip(rows, answers, strict=True)
        if (row["tone"], row["after"] is None) in kinds
    ]
    if not kept:
        return {"syllables": 0}
    called = [answer for _, answer in kept]
    return {
        "syllables": len(kept),
        "named": round(float(np.mean([tone == answer for tone, answer in kept])), 4),
        "called": {str(tone): called.count(tone) for tone in measure.TONES},
    }


def final() -> None:
    results = read_json(HERE / "results.json")
    if "final" in results:
        raise SystemExit("Scored already. Remove `final` from results.json to do it again.")
    seed = CONFIG["seed"]
    winner = results["choose"]["extractor"]["winner"]
    sets, times = load("csmsc", "ompal")
    tracks, table = read_tracks(winner), shapes.shapes()
    result: dict[str, Any] = {}
    for name, items in sets.items():
        rows, reasons = rows_of(items, tracks, times)
        rows = [row for row in rows if row["certain"]]
        most = max(measure.TONES, key=lambda tone: sum(r["tone"] == tone for r in rows))
        one_alone, _ = rows_of(items, tracks, times, alone=True)
        one_alone = [row for row in one_alone if row["certain"]]
        exact = rows_of(items, tracks, times, "truth")[0] if name == "csmsc" else []
        result[name] = {
            "sentences": len(items),
            "syllables": len(rows),
            "without_a_curve": reasons,
            "always_the_most_frequent_tone": round(measure.share(rows, [most] * len(rows)), 4),
        }
        for kind in ("both", "shape", "height"):
            answers = measure.nearest(rows, table, kind)
            result[name][kind] = {
                "named": round(measure.share(rows, answers), 4),
                "interval": measure.interval(rows, answers, seed),
                "voice_from_one_sentence": round(
                    measure.share(one_alone, measure.nearest(one_alone, table, kind)), 4
                ),
                "by_tone": {
                    str(tone): group(rows, answers, (tone, False), (tone, True))
                    for tone in measure.TONES
                },
                "third_inside": group(rows, answers, (3, False)),
                "third_before_a_break": group(rows, answers, (3, True)),
            }
            if exact:
                result[name][kind]["with_hand_checked_times"] = round(
                    measure.share(exact, measure.nearest(exact, table, kind)), 4
                )
        if name == "csmsc":
            result[name]["final_start"] = final_starts(items, tracks, times)
        # The pictures show failures of the better kind.
        best = max(("both", "shape"), key=lambda one: result["csmsc"][one]["named"])
        answers = measure.nearest(rows, table, best)
        failures = [
            {"id": r["id"], "position": r["position"], "tone": r["tone"], "nearest": a}
            for r, a in zip(rows, answers, strict=True)
            if r["tone"] != a
        ]
        write_json(OUTPUT / f"failures-{name}.json", failures)
    save("final", result)


# ---------- files -----------------------------------------------------------------------------


def afterwards() -> None:
    """Questions that came up after the final run. No decision uses the answers."""
    winner = read_json(HERE / "results.json")["choose"]["extractor"]["winner"]
    sets, times = load("shapes", "choose", "csmsc", "ompal")
    tracks, table = read_tracks(winner), shapes.shapes()
    result: dict[str, Any] = {"third_tones_before_a_break": {}, "ompal": {}}
    for name, borders in (("choose", "truth"), ("csmsc", "truth"), ("shapes", "ours")):
        rows, _ = rows_of(sets[name], tracks, times, borders)
        points = np.array(
            [row["points"] for row in rows if row["tone"] == 3 and row["after"] is None]
        )
        rise = points[:, -1] - np.nanmin(points, axis=1)
        result["third_tones_before_a_break"][name] = {
            "syllables": len(points),
            "end_1_semitone_above_their_lowest": round(float(np.mean(rise > 1)), 3),
            "end_2_semitones_above_their_lowest": round(float(np.mean(rise > 2)), 3),
        }
    rows, _ = rows_of(sets["choose"], tracks, times, "truth")
    apart: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        usual = shapes.pick(table, row["tone"], row["before"], row["after"]).points
        place = "1-3" if row["position"] < 3 else "4-15" if row["position"] < 15 else "16 and later"
        apart[place].append(float(np.nanmean(np.array(row["points"]) - usual)))
    result["semitones_above_the_expected_height_by_position"] = {
        place: round(float(np.mean(found)), 2) for place, found in apart.items()
    }
    praat_tracks = read_tracks("praat")
    for speaker in sorted({one["speaker"] for one in sets["ompal"]}):
        items = [one for one in sets["ompal"] if one["speaker"] == speaker]
        rows, _ = rows_of(items, tracks, times)
        voice = measure_voice([tracks[one["id"]] for one in items])
        assert voice is not None
        tones = [tone for one in items for tone in one["tones"]]
        there = {tone: sum(row["tone"] == tone for row in rows) for tone in measure.TONES}
        certain = [row for row in rows if row["certain"]]
        result["ompal"][speaker] = {
            "median_hertz": round(voice.median),
            "syllables": len(tones),
            "without_a_curve": len(tones) - len(rows),
            "without_a_curve_with_praat": len(tones) - len(rows_of(items, praat_tracks, times)[0]),
            "share_without_a_curve_by_tone": {
                str(tone): round(1 - count / tones.count(tone), 3) for tone, count in there.items()
            },
            "named": round(measure.share(certain, measure.nearest(certain, table)), 3),
            "named_by_shape": round(
                measure.share(certain, measure.nearest(certain, table, "shape")), 3
            ),
        }
    save("looked_at_afterwards", result)


def pictures() -> None:
    """Ten sentences of each set, drawn at random from those with a failure, by the library."""
    winner = read_json(HERE / "results.json")["choose"]["extractor"]["winner"]
    sets, _ = load("csmsc", "ompal")
    tracks = read_tracks(winner)
    folder = OUTPUT / "pictures"
    folder.mkdir(exist_ok=True)
    for name, items in sets.items():
        failures = defaultdict(list)
        for one in read_json(OUTPUT / f"failures-{name}.json"):
            failures[one["id"]].append(one)
        known = {one["id"]: one for one in items}
        for key in sorted(random.Random(CONFIG["seed"]).sample(sorted(failures), 10)):
            item = known[key]
            same = [tracks[one["id"]] for one in items if one["speaker"] == item["speaker"]]
            tones = "".join(map(str, item["tones"]))
            analysis = analyze(item["wav"], item["text"], tones=tones, voice=measure_voice(same))
            save_picture(analysis, folder / f"{name}-{key}.png")
            characters = [one.character for one in analysis.target]
            print(
                f"{name}-{key}:",
                ", ".join(
                    f"{characters[one['position']]} ({one['position'] + 1}) {one['tone']}, "
                    f"nearest {one['nearest']}"
                    for one in failures[key]
                ),
            )


def save(name: str, part: dict[str, Any]) -> None:
    path = HERE / "results.json"
    results = read_json(path) if path.exists() else {}
    results[name] = part
    write_json(path, results)
    print(json.dumps(part, ensure_ascii=False, indent=1))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path: Path) -> list[Row]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    stages = {
        "fetch": fetch,
        "align": align,
        "shapes": make_shapes,
        "choose": choose,
        "package": package,
        "final": final,
        "afterwards": afterwards,
        "pictures": pictures,
    }
    parser.add_argument("stage", choices=[*stages, "extract"])
    parser.add_argument("--extractor", choices=measure.EXTRACTORS)
    arguments = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if arguments.stage != "extract":
        stages[arguments.stage]()
    elif arguments.extractor is None:
        parser.error("extract needs --extractor")
    else:
        extract(arguments.extractor)


if __name__ == "__main__":
    main()
