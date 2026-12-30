"""Which voice of a newer Gemini can speak slowly in place of Kore of 2.5? The rules are in `women.json`.

    uv run --env-file .env python experiments/slow-speech/women.py record    # 20 minutes, 25 cents
    uv run python experiments/slow-speech/women.py report                    # -> women-results.json

With `--clear Kore Charon` these say the same phrases with the direction of the clear recordings.

    uv run python experiments/slow-speech/women.py build                     # the blind listening
    uv run --env-file .env python experiments/slow-speech/women.py push      # publishes it in Goldset
    uv run --env-file .env python experiments/slow-speech/women.py pull      # -> women-labels.json

Recorded and checked like the phrases themselves, but into `data/slow-women/`, with a store of its own,
so that nothing of it reaches the app. One voice after the other: Google's limit counts by model.
"""

import argparse
import hashlib
import json
import random
import shutil
import sys
import time
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace
from functools import partial
from pathlib import Path
from statistics import mean
from typing import Any, Literal

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parent / "phrases"), str(HERE.parent / "reference-voice")]

import record as recorder  # noqa: E402
from goldset_task import as_spoken  # noqa: E402
from slow_task import convert, goldset  # noqa: E402

from mandarin_speech_coach import google_voices, pitch  # noqa: E402
from mandarin_speech_coach.audio import decode  # noqa: E402
from mandarin_speech_coach.phrase import parse_phrase  # noqa: E402
from mandarin_speech_coach.reference import ReferenceVoice, speak, voice_named  # noqa: E402

CONFIG = json.loads((HERE / "women.json").read_text("utf-8"))
OUTPUT = recorder.ROOT / "data/slow-women"
TASK = OUTPUT / "gemini-3-8-voices"
KEY = OUTPUT / "key.json"
LABELS = HERE / "women-labels.json"
QUESTION = (
    "{voices} the phrase {pace}. How gladly would you listen to it and repeat it? Mark each one. "
    "The pinyin is how it should sound here, tone changes included."
)


def candidate(
    model: str, name: str, speaker: Literal["woman", "man"], slow: bool = True
) -> ReferenceVoice:
    version = model.split("-")[1]
    pace = "slow" if slow else "clear"
    return replace(
        voice_named("gemini-charon"),
        id=f"gemini-{version}-{name.lower()}-{pace}",
        name=f"Gemini {version} {name}, {pace}",
        speaker=speaker,
        model=model,
        called=name,
        slow=slow,
    )


def candidates(clear: Sequence[str]) -> list[ReferenceVoice]:
    """All of them slowly, or those named clearly, by the newest model."""
    voices = [tuple(one) for one in CONFIG["voices"]]
    if not clear:
        return [candidate(model, name, speaker) for model, name, speaker in voices]
    return [
        candidate(model, name, speaker, slow=False)
        for model, name, speaker in voices
        if name in clear and model.startswith(google_voices.AGENT_MODELS)
    ]


def takes_of(voice: ReferenceVoice) -> recorder.Takes:
    return recorder.Takes(OUTPUT, OUTPUT / "store", CONFIG["phrases"], [voice])


def record(voices: Sequence[ReferenceVoice]) -> None:
    google_voices.login.headers()  # a wrong login ends it here, before anything is sent
    hear = partial(recorder.recognize, folder=OUTPUT / "check")
    for voice in voices:
        reason = recorder.record(
            takes_of(voice), CONFIG["limit_dollars"], speak, hear, say=partial(print, flush=True)
        )
        if reason:
            sys.exit(reason)


def report(voices: Sequence[ReferenceVoice], results: Path) -> None:
    found = []
    for voice in voices:
        takes = takes_of(voice)
        rows = [row for phrase in takes.phrases for row in takes.of(phrase, voice)]
        first = [row for row in rows if row["take"] == 1]
        sounds = [(OUTPUT / f"flac/{row['id']}.flac").read_bytes() for row in first if row["id"]]
        measured = pitch.measure_voice([pitch.extract(decode(one)) for one in sounds])
        assert measured
        found.append(
            {
                "voice": voice.name,
                "first_takes": len(first),
                "doubted": sum(not takes.good(row) for row in first),
                "said_twice": sum(recorder.twice(takes, row) for row in first),
                "failed": [one for one in takes.phrases if not takes.stored(one, voice)],
                "seconds": round(sum(row.get("seconds", 0) for row in first), 1),
                "hertz": [round(measured.median, 1), round(measured.lowest, 1)]
                + [round(measured.highest, 1)],
                "doubts": [
                    [row["phrase"], row["take"], takes.heard.get(row["id"], row["wrong"])]
                    for row in rows
                    if not takes.good(row)
                ],
            }
        )
        print(found[-1])
    results.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", "utf-8")


# ---------- the listening ---------------------------------------------------------------------


def recordings(part: dict[str, Any]) -> dict[str, dict[str, Path]]:
    """For each voice of a part the good recordings by phrase: what the app would play."""
    voices = candidates(part["voices"] if part["clear"] else [])
    sources = [
        (voice, takes_of(voice))
        for voice in voices
        if voice.called in part["voices"] and voice.model.startswith(google_voices.AGENT_MODELS)
    ]
    if part["present"]:
        # Charon's slow ones are the first trial, with the model that he had until then.
        charon = replace(voice_named("gemini-charon"), id="gemini-charon-slow", slow=True)
        present = voice_named(part["present"]) if part["clear"] else charon
        folder = recorder.OUTPUT if part["clear"] else recorder.SETS["slow"][0]
        takes = recorder.Takes(folder, recorder.STORE, CONFIG["phrases"], [present])
        sources.append((present, takes))
    return {
        voice.id: {
            phrase: takes.folder / f"flac/{row['id']}.flac"
            for phrase in CONFIG["phrases"]
            if (row := takes.in_app(phrase, voice))
        }
        for voice, takes in sources
    }


def screens(rng: random.Random) -> list[dict[str, Any]]:
    found = []
    for part in CONFIG["listening"]["parts"]:
        files = recordings(part)
        kinds: list[list[str]] = [[], [], []]
        for phrase in CONFIG["phrases"]:
            if all(phrase in one for one in files.values()):
                kinds[min(len(parse_phrase(phrase)), 3) - 1].append(phrase)
        for kind, count in zip(kinds, part["phrases"], strict=True):
            for phrase in rng.sample(kind, count):
                clips = {voice: one[phrase] for voice, one in files.items()}
                found.append({"part": part["name"], "phrase": phrase, "clips": clips})
    return found


def build() -> None:
    if KEY.exists():
        sys.exit("The key exists. Without it answers cannot be read, so it is not replaced.")
    rng = random.Random(CONFIG["seed"])
    first = screens(rng)
    rng.shuffle(first)
    half = len(first) // 2
    again = [{**one, "repeat": True} for one in first[: CONFIG["listening"]["repeated_screens"]]]
    late = first[half:] + again
    rng.shuffle(late)
    shutil.rmtree(TASK, ignore_errors=True)
    (TASK / "data").mkdir(parents=True)
    shutil.copytree(HERE / "goldset_ui", TASK / "ui")
    key: dict[str, Any] = {}
    items = []
    for number, one in enumerate(first[:half] + late):
        clips = list(one["clips"].items())
        rng.shuffle(clips)
        names = []
        for voice, source in clips:
            digest = hashlib.sha256(f"{CONFIG['seed']}".encode() + source.read_bytes()).hexdigest()
            name = f"data/{digest[:14]}.m4a"
            if name not in key:
                key[name] = voice
                convert(source, TASK / name, 1)
            names.append({"clip": name, "speed": 1})
        id = hashlib.sha256(f"{CONFIG['seed']}-{number}".encode()).hexdigest()[:12]
        key[id] = {"part": one["part"], "phrase": one["phrase"], "repeat": "repeat" in one}
        voices = "Several women say" if one["part"].startswith("women") else "A man says"
        pace = "slowly" if one["part"].endswith("slow") else "at a normal pace"
        question = QUESTION.format(voices=voices, pace=pace)
        items.append(
            {"id": id, "question": question, "syllables": as_spoken(one["phrase"]), "clips": names}
        )
    about = {
        "id": TASK.name,
        "title": "Mandarin: new voices",
        "description": "Which voice is the best one to repeat?",
        "source_repo": "mandarin-speech-coach",
        "state": "active",
        "order": "file",
        "created": time.strftime("%Y-%m-%d"),
    }
    (TASK / "task.json").write_text(json.dumps(about, ensure_ascii=False, indent=1), "utf-8")
    lines = "".join(json.dumps(one, ensure_ascii=False) + "\n" for one in items)
    (TASK / "items.jsonl").write_text(lines, "utf-8")
    KEY.write_text(json.dumps(key, ensure_ascii=False, indent=1), "utf-8")
    print(f"{len(items)} screens, {sum(len(one['clips']) for one in items)} clips")


def pull() -> None:
    folder = OUTPUT / "labels"
    goldset("pull", TASK.name, "--to", str(folder))
    key = json.loads(KEY.read_text("utf-8"))
    latest = json.loads((folder / f"{TASK.name}.latest.json").read_text("utf-8"))
    answers = []
    for id, event in latest.items():
        value = event["value"]
        voices = dict(zip("ABCDEFG", (key[one] for one in value["shown"]), strict=False))
        answers.append(
            {
                **key[id],
                "status": event["status"],
                "marks": {voices[one]: mark for one, mark in value.get("marks", {}).items()},
                "wrong": [voices[one] for one in value.get("wrong", {})],
                "apart": [voices[one] for one in value.get("apart", {})],
                "note": value.get("note"),
            }
        )
    LABELS.write_text(json.dumps(answers, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(answers)} answers")
    for part, marks in averages(answers).items():
        print(part, marks)


def averages(answers: Sequence[dict[str, Any]]) -> dict[str, dict[str, float]]:
    """By part and voice, first showings only; `varies` is the difference on repeated screens."""
    marks: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    first = {(one["part"], one["phrase"]): one["marks"] for one in answers if not one["repeat"]}
    for (part, _), given in first.items():
        for voice, mark in given.items():
            marks[part][voice].append(mark)
    found = {
        part: {voice: round(mean(given), 2) for voice, given in sorted(voices.items())}
        for part, voices in marks.items()
    }
    twice = [
        abs(mark - before[voice])
        for one in answers
        if one["repeat"] and (before := first.get((one["part"], one["phrase"])))
        for voice, mark in one["marks"].items()
        if voice in before
    ]
    return found | ({"varies": {"all": round(mean(twice), 2)}} if twice else {})


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("stage", choices=("record", "report", "build", "push", "pull"))
    parser.add_argument("--clear", nargs="+", default=(), metavar="VOICE", help="not slowly")
    given = parser.parse_args(arguments)
    voices = candidates(given.clear)
    if given.stage == "record":
        record(voices)
    elif given.stage == "build":
        build()
    elif given.stage == "push":
        goldset("push", str(TASK))
    elif given.stage == "pull":
        pull()
    else:
        report(voices, HERE / f"women-{'clear' if given.clear else 'results'}.json")


if __name__ == "__main__":
    main()
