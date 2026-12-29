"""Which voice should say the phrases? Stages:

    speak   --system wavenet --way spoken [--phrases 2,3] [--voices 1] [--take 2]
    pace    the chosen Kokoro voices once more, slower
    check   what our own model and the pitch say about every recording that is new
    report  the numbers of results.json

    uv run --env-file .env python experiments/reference-voice/reference_run.py speak --system wavenet --way free

`.env` holds CLOUDSDK_ACTIVE_CONFIG_NAME and SPEECH_COACH_GOOGLE_PROJECT, for Google's voices only.
Sound stays in data/experiments/reference-voice/, what was heard in it goes to checks.jsonl.
"""

import argparse
import json
import statistics
import subprocess
import sys
import wave
from collections import defaultdict
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from functools import cache
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import voices_google  # noqa: E402

from mandarin_speech_coach import audio, kokoro_voices, pitch, shapes  # noqa: E402
from mandarin_speech_coach.acoustic import baseline  # noqa: E402
from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase  # noqa: E402
from mandarin_speech_coach.pinyin import NEUTRAL_TONE  # noqa: E402
from mandarin_speech_coach.pipeline import analyze  # noqa: E402

OUTPUT = ROOT / "data" / "experiments" / "reference-voice"
SOUND = OUTPUT / "sound"
CHECKS = HERE / "checks.jsonl"
LABELS, LABELS_SLOW = HERE / "labels.json", HERE / "labels-slow.json"
CONFIG: dict[str, Any] = json.loads((HERE / "config.json").read_text("utf-8"))
PHRASES = [text for text, _ in CONFIG["phrases"]]
WAYS = CONFIG["ways"]
TONES = (1, 2, 3, 4, NEUTRAL_TONE)
PACED = {"women": "zf_078", "men": "zm_029"}
"""The local voices that the first listening kept."""

Row = dict[str, Any]


def voices(system: str) -> list[str]:
    spec = CONFIG["systems"][system]
    return [*spec["women"], *spec["men"]]


def is_woman(system: str, voice: str) -> bool:
    return voice in CONFIG["systems"][system]["women"]


# ---------- what is said ----------------------------------------------------------------------


def pinyin(syllables: Sequence[PhraseSyllable], way: str) -> list[str] | None:
    if way == "free":
        return None
    said = []
    for one in syllables:
        usual = one.spoken[0]
        tone = usual if way == "spoken" or usual == NEUTRAL_TONE else one.tone
        said.append(f"{one.pinyin[:-1]}{tone}")
    return said


def jobs(system: str, way: str, chosen: Iterable[str], numbers: Iterable[int], take: int) -> list:
    spec = CONFIG["systems"][system]
    mistakes = {number: (at, wrong) for number, at, wrong in CONFIG["mistakes"]["said"]}
    swapped = CONFIG["readings"]["swapped"]
    numbers = list(numbers)
    if way in ("mistake", "swapped"):
        numbers = list(mistakes) if way == "mistake" else [int(one) for one in swapped]
    found = []
    for voice in chosen:
        for number in numbers:
            syllables = parse_phrase(PHRASES[number])
            said = pinyin(syllables, "spoken" if way in ("mistake", "swapped") else way)
            if way == "mistake" and said:
                at, wrong = mistakes[number]
                said[at] = wrong
            if way == "swapped" and said:
                for at, wrong in swapped[str(number)].items():
                    said[int(at)] = wrong
            found.append(
                {
                    "path": str(SOUND / system / voice / way / f"{number:02}-{take}.wav"),
                    "repository": spec.get("model"),
                    "voice": voice,
                    "phrase": PHRASES[number],
                    "syllables": [asdict(one) for one in syllables],
                    "said": said,
                    "seed": take,
                }
            )
    return [one for one in found if not Path(one["path"]).exists()]


def speak(options: argparse.Namespace) -> None:
    system = options.system
    spec = CONFIG["systems"][system]
    chosen = options.voices.split(",") if options.voices else voices(system)
    numbers = (
        [int(one) for one in options.phrases.split(",")] if options.phrases else range(len(PHRASES))
    )
    todo = jobs(system, options.way, chosen, numbers, options.take)
    print(f"{system}, {options.way}: {len(todo)} recordings to make", flush=True)
    if not todo:
        return
    if system in ("wavenet", "chirp3-hd") or system.startswith("gemini"):

        def one_job(job: Row) -> None:
            body = voices_google.request(system, spec, job["voice"], job, job["said"])
            sound = voices_google.speak(body)
            Path(job["path"]).parent.mkdir(parents=True, exist_ok=True)
            Path(job["path"]).write_bytes(sound)

        # Gemini voices have a quota of requests in a minute.
        with ThreadPoolExecutor(2 if system.startswith("gemini") else 8) as pool:
            list(pool.map(one_job, todo))
        return
    OUTPUT.mkdir(parents=True, exist_ok=True)
    listed = OUTPUT / f"jobs-{system}-{options.way}-{options.take}.json"
    listed.write_text(json.dumps(todo, ensure_ascii=False), "utf-8")
    script = "voices_qwen.py" if system.startswith("qwen") else "voices_kokoro.py"
    subprocess.run(["nice", "-n", "15", "uv", "run", str(HERE / script), str(listed)], check=True)


def pace(_: argparse.Namespace) -> None:
    """Through the library, so that the app will say exactly what was listened to."""
    for group, voice in PACED.items():
        for number, phrase in enumerate(PHRASES):
            syllables = parse_phrase(phrase)
            said = pinyin(syllables, "spoken")
            assert said is not None
            for one in CONFIG["pace"]["paces"]:
                path = SOUND / pace_path(voice, one, number)
                if path.exists():
                    continue
                path.parent.mkdir(parents=True, exist_ok=True)
                with wave.open(str(path), "wb") as file:
                    file.setnchannels(1)
                    file.setsampwidth(2)
                    file.setframerate(kokoro_voices.RATE)
                    file.writeframes(kokoro_voices.speak(syllables, said, voice, one).tobytes())
        print(f"{group}: {voice} is recorded", flush=True)


def pace_path(voice: str, one: float, number: int) -> str:
    way = "spoken" if one == 1 else f"spoken-{one}"
    return f"kokoro-1.1/{voice}/{way}/{number:02}-1.wav"


# ---------- what is heard ---------------------------------------------------------------------


def check(_: argparse.Namespace) -> None:
    lines = CHECKS.read_text("utf-8").splitlines() if CHECKS.exists() else []
    rows = [json.loads(line) for line in lines]
    known = {one["sound"] for one in rows}
    by_voice = defaultdict(list)
    for path in sorted(SOUND.glob("*/*/*/*.wav")):
        if path.parts[-2] == "swapped":
            continue  # for readings.py
        by_voice[path.parts[-4], path.parts[-3]].append(path)
    for (system, voice), paths in by_voice.items():
        new = [one for one in paths if str(one.relative_to(SOUND)) not in known]
        if not new:
            continue
        # The median of one short phrase says little, so it comes from all of this voice.
        speaker = pitch.measure_voice([pitch.extract(audio.load(one).samples) for one in paths])
        assert speaker is not None, voice
        found = [look(path, system, voice, speaker) for path in new]
        with CHECKS.open("a", encoding="utf-8") as file:
            file.writelines(json.dumps(one, ensure_ascii=False) + "\n" for one in found)
        flags = sum(len(one["flags"]) for one in found)
        print(f"{system} {voice}: {len(found)} new, {flags} flags", flush=True)


def look(path: Path, system: str, voice: str, speaker: pitch.Voice) -> Row:
    number, take = map(int, path.stem.split("-"))
    analysis = analyze(path, PHRASES[number], baseline(), voice=speaker)
    around = shapes.neighbours(
        [one.spoken[0] for one in analysis.target], [one.break_after for one in analysis.target]
    )
    heard_as = {
        one.target: (analysis.heard[one.heard] if one.heard is not None else None, one.wrong)
        for one in analysis.pairs
        if one.target is not None
    }
    syllables = []
    flags: dict[int, list[str]] = {}
    for at, (one, sides) in enumerate(zip(analysis.target, around, strict=True)):
        heard, wrong = heard_as[at]
        tone = nearest(one.melody.said.points, sides)
        sounds: list[str] = [part for part in wrong if part != "tone"]
        if heard is None:
            flags[at] = ["missing"]
        elif sounds:
            flags[at] = sounds
        if heard is not None and "tone" in wrong and tone not in one.spoken:
            flags[at] = [*flags.get(at, []), "tone"]
        syllables.append([heard.pinyin if heard else None, tone, one.melody.said.reason])
    return {
        "sound": str(path.relative_to(SOUND)),
        "system": system,
        "voice": voice,
        "way": path.parts[-2],
        "phrase": number,
        "take": take,
        "seconds": round(analysis.target[-1].end - analysis.target[0].start, 2),
        "heard": syllables,
        "added": sum(one.target is None for one in analysis.pairs),
        "flags": flags,
    }


# ---------- what it means ---------------------------------------------------------------------


def final_way(system: str) -> str:
    """Told the usual spoken tones where that is possible: the result of `ways`."""
    return "spoken" if CONFIG["systems"][system]["told"] else "free"


@cache
def rows() -> list[Row]:
    return [json.loads(line) for line in CHECKS.read_text("utf-8").splitlines()]


@cache
def final_rows(take: int) -> dict[tuple[str, str, int], Row]:
    """What each voice said, in the way that the app would use."""
    return {
        (one["system"], one["voice"], one["phrase"]): one
        for one in rows()
        if one["take"] == take and one["way"] == final_way(one["system"])
    }


@cache
def flagged() -> dict[tuple[int, int], set[tuple[str, str]]]:
    """For every syllable of every phrase, the voices for which our check has a doubt."""
    found = defaultdict(set)
    for (system, voice, number), row in final_rows(1).items():
        for at in row["flags"]:
            found[number, int(at)].add((system, voice))
    return found


def suspicious(system: str, voice: str) -> list[tuple[int, int]]:
    """Flagged for this voice, but for fewer than half of the others: then the voice is suspect."""
    asked = defaultdict(set)
    for one, other, number in final_rows(1):
        asked[number].add((one, other))
    me = (system, voice)
    return [
        (number, at)
        for (number, at), found in sorted(flagged().items())
        if me in found and len(found - {me}) < len(asked[number] - {me}) / 2
    ]


def stays(system: str, voice: str) -> list[tuple[int, int]]:
    """Suspicious in the second take too, or never made again."""
    again = final_rows(2)
    return [
        (number, at)
        for number, at in suspicious(system, voice)
        if (row := again.get((system, voice, number))) is None or str(at) in row["flags"]
    ]


def ranked(system: str, group: str) -> list[tuple[int, int, int, str]]:
    """Fewest doubts first: those that stay, all suspicious ones, all flags."""
    found = []
    for voice in CONFIG["systems"][system][group]:
        mine = [
            row for (one, other, _), row in final_rows(1).items() if (one, other) == (system, voice)
        ]
        flags = sum(len(row["flags"]) for row in mine)
        found.append((len(stays(system, voice)), len(suspicious(system, voice)), flags, voice))
    return sorted(found)


def chosen(group: str) -> list[tuple[str, str]]:
    """The best voice of each system. The two Gemini models count as one."""
    best = {system: ranked(system, group)[0] for system in CONFIG["systems"]}
    most = CONFIG["changed_before_any_listening"]["most_suspicious"]
    best = {system: one for system, one in best.items() if one[1] <= most}
    gemini = min((one for one in best if one.startswith("gemini")), key=lambda one: best[one][:3])
    return [
        (system, one[-1])
        for system, one in best.items()
        if system == gemini or not system.startswith("gemini")
    ]


def finalists(group: str) -> list[dict[int, str]]:
    """For each chosen voice, the first take of every phrase: what the app would play."""
    return [
        {number: final_rows(1)[system, voice, number]["sound"] for number in range(len(PHRASES))}
        for system, voice in chosen(group)
    ]


def listened_to() -> list[tuple[str, str]]:
    return [one for group in ("women", "men") for one in chosen(group)]


def left_over(voices: Iterable[tuple[str, str]]) -> list[tuple[str, int]]:
    """Their syllables that stay suspicious, for the owner's ear."""
    return [
        (final_rows(1)[system, voice, number]["sound"], at)
        for system, voice in voices
        for number, at in stays(system, voice)
    ]


def mistakes_noticed() -> dict[str, list[int]]:
    """Of the syllables said wrong on purpose, how many the check flags."""
    places = {number: at for number, at, _ in CONFIG["mistakes"]["said"]}
    found: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for one in rows():
        if one["way"] == "mistake":
            found[f"{one['system']} {one['voice']}"][0] += (
                str(places[one["phrase"]]) in one["flags"]
            )
            found[f"{one['system']} {one['voice']}"][1] += 1
    return dict(found)


def tones_by_way() -> dict[str, dict[str, list[int]]]:
    """Thirds, 一 and 不 that change: how often the nearest shape is that of an accepted tone."""
    found: dict[str, dict[str, list[int]]] = defaultdict(dict)
    for one in rows():
        if one["phrase"] not in CONFIG["tones_test"] or one["take"] != 1 or one["way"] not in WAYS:
            continue
        count = found[one["system"]].setdefault(one["way"], [0, 0])
        for target, (_, tone, _) in zip(
            parse_phrase(PHRASES[one["phrase"]]), one["heard"], strict=True
        ):
            if target.spoken[0] not in (target.tone, NEUTRAL_TONE):
                count[0] += tone in target.spoken
                count[1] += 1
    return dict(found)


def report(_: argparse.Namespace) -> None:
    results = {
        "recordings": len(rows()),
        "tones_by_way": tones_by_way(),
        "mistakes_noticed": mistakes_noticed(),
        "flagged_for_half_of_the_voices": [
            [PHRASES[number], at, len(found)]
            for (number, at), found in sorted(flagged().items())
            if len(found) >= len({one[:2] for one in final_rows(1)}) / 2
        ],
        "voices": {
            system: {
                group: [
                    {"voice": voice, "stays": stay, "suspicious": doubt, "flags": flags}
                    for stay, doubt, flags, voice in ranked(system, group)
                ]
                for group in ("women", "men")
            }
            for system in CONFIG["systems"]
        },
        "chosen_for_listening": {group: chosen(group) for group in ("women", "men")},
        "left_over": left_over(listened_to()),
        "listening": listened(),
        "recordings_with_added_syllables": with_added(),
        "ranges_in_hertz": ranges(),
        "pace": paced(),
        "slow_voices": slow_voices(),
    }
    text = json.dumps(results, ensure_ascii=False, indent=1) + "\n"
    (HERE / "results.json").write_text(text, "utf-8")
    print(text)


# ---------- what the owner said ----------------------------------------------------------------


def places(marks: Row) -> dict[str, float]:
    """1 is the best of a screen. Equal marks share their places: 5, 4, 4, 2 is 1, 2.5, 2.5, 4.

    They compare the voices of one screen only, so it does not matter that a 4 may mean less on
    the next one.
    """
    return {
        sound: 1
        + sum(other > mark for other in marks.values())
        + (sum(other == mark for other in marks.values()) - 1) / 2
        for sound, mark in marks.items()
    }


def variation(first: Sequence[Row], again: Sequence[Row]) -> float:
    """The average difference between two answers to the same screen."""
    before = {(one["group"], one["phrase"]): one["values"] for one in first}
    apart = [
        abs(value - before[one["group"], one["phrase"]][sound])
        for one in again
        for sound, value in one["values"].items()
    ]
    return round(statistics.mean(apart), 2)


def answered(labels: Path, by_place: bool) -> tuple[list[Row], list[Row]]:
    """The screens with marks, those shown for the first time and the repeated ones."""
    screens = [
        {**one, "values": places(one["marks"]) if by_place else one["marks"]}
        for one in json.loads(labels.read_text("utf-8"))
        if "marks" in one
    ]
    return [one for one in screens if not one["repeat"]], [one for one in screens if one["repeat"]]


def listened() -> Row:
    """Each voice's average mark and place, from the first showings only."""
    if not LABELS.exists():
        return {}
    marked, marked_again = answered(LABELS, by_place=False)
    placed, placed_again = answered(LABELS, by_place=True)
    table = []
    for group in ("women", "men"):
        for system, voice in chosen(group):
            name = f"{system}/{voice}/"
            said = [final_rows(1)[system, voice, number] for number in range(len(PHRASES))]
            table.append(
                {
                    "voice": f"{system} {voice}",
                    "group": group,
                    "screens": len([one for one in marked if one["group"] == group]),
                    "mark": average(marked, name),
                    "place": average(placed, name),
                    "something_wrong": [
                        PHRASES[one["phrase"]]
                        for one in marked
                        if any(name in sound for sound in one["wrong"])
                    ],
                    "seconds_per_syllable": per_syllable(said),
                }
            )
    checks = [one for one in json.loads(LABELS.read_text("utf-8")) if "check" in one]
    return {
        "voices": sorted(table, key=lambda one: -one["mark"]),
        "variation_of_marks": variation(marked, marked_again),
        "variation_of_places": variation(placed, placed_again),
        "syllables_asked": [
            [one["check"], one["syllable"], one["answer"]]
            for one in sorted(checks, key=lambda one: (one["check"], one["syllable"]))
        ],
    }


def with_added() -> dict[str, dict[str, list[int]]]:
    """In how many first recordings of a system our model hears syllables that nobody asked for."""
    found: dict[str, dict[str, list[int]]] = defaultdict(dict)
    for one in rows():
        if one["way"] in WAYS and one["take"] == 1:
            count = found[one["system"]].setdefault(one["way"], [0, 0])
            count[0] += one["added"] > 0
            count[1] += 1
    return dict(found)


def ranges() -> dict[str, Row]:
    """The pitch of the voices listened to, over all their phrases, for the library's table."""
    found = {}
    slow = [(system, voice) for system, voice in CONFIG["slow_voices"]["voices"]]
    for group in (chosen("women"), chosen("men"), slow):
        for system, voice in group:
            # Chirp 3 will read freely: told the pinyin, it says more than it should.
            way = "free" if system == "chirp3-hd" else final_way(system)
            paths = sorted((SOUND / system / voice / way).glob("*-1.wav"))
            if not paths:
                continue
            speaker = pitch.measure_voice([pitch.extract(audio.load(one).samples) for one in paths])
            assert speaker is not None
            found[f"{system} {voice}"] = {
                part: round(value, 1) for part, value in asdict(speaker).items()
            }
    return found


def paced() -> dict[str, dict[str, Row]]:
    """For each local voice and pace: the doubts of our check, and the length."""
    found: dict[str, dict[str, Row]] = {}
    for voice in PACED.values():
        found[voice] = {}
        for one in CONFIG["pace"]["paces"]:
            sounds = {pace_path(voice, one, number) for number in range(len(PHRASES))}
            mine = [row for row in rows() if row["sound"] in sounds]
            if mine:
                found[voice][str(one)] = {
                    "flagged": sum(len(row["flags"]) for row in mine),
                    "with_added": sum(row["added"] > 0 for row in mine),
                    "seconds_per_syllable": per_syllable(mine),
                }
    return found


def slow_voices() -> list[Row]:
    """The men of the second listening: length, doubts, and the owner's marks and places."""
    found = []
    screens = {
        name: answered(LABELS_SLOW, by_place=name == "place") if LABELS_SLOW.exists() else None
        for name in ("mark", "place")
    }
    for system, voice in CONFIG["slow_voices"]["voices"]:
        said = [final_rows(1)[system, voice, number] for number in range(len(PHRASES))]
        row = {
            "voice": f"{system} {voice}",
            "seconds_per_syllable": per_syllable(said),
            "suspicious": len(suspicious(system, voice)),
            "stays": len(stays(system, voice)),
        }
        for name, both in screens.items():
            if both:
                row[name] = average(both[0], f"{system}/{voice}/")
                row[f"variation_of_{name}s"] = variation(*both)
        found.append(row)
    return found


def average(screens: Sequence[Row], name: str) -> float:
    values = [value for one in screens for sound, value in one["values"].items() if name in sound]
    return round(statistics.mean(values), 2)


def per_syllable(said: Sequence[Row]) -> float:
    return round(sum(one["seconds"] for one in said) / sum(len(one["heard"]) for one in said), 2)


def nearest(points: Sequence[float | None] | None, sides: tuple[int | None, int | None]) -> Any:
    """The tone whose usual shape between these neighbours comes closest. None without a curve."""
    apart = {tone: pitch.distance(points, shapes.expected(tone, *sides).points) for tone in TONES}
    known = {tone: one.shape for tone, one in apart.items() if one is not None}
    return min(known, key=lambda tone: known[tone]) if known else None


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("speak")
    command.add_argument("--system", required=True, choices=CONFIG["systems"])
    command.add_argument("--way", required=True, choices=[*CONFIG["ways"], "mistake", "swapped"])
    command.add_argument("--phrases", help="numbers, with commas between them")
    command.add_argument("--voices", help="names, with commas between them")
    command.add_argument("--take", type=int, default=1)
    command.set_defaults(run=speak)
    commands.add_parser("pace").set_defaults(run=pace)
    commands.add_parser("check").set_defaults(run=check)
    commands.add_parser("report").set_defaults(run=report)
    options = parser.parse_args()
    options.run(options)


if __name__ == "__main__":
    main()
