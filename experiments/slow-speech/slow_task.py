"""Really slow recordings against stretched ones: a pilot, and the owner's blind listening in Goldset
(https://github.com/anton-dergunov/goldset). The rules are in `config.json`.

    export GOLDSET=<path to goldset>/bin/goldset
    uv run --env-file .env python experiments/slow-speech/slow_task.py record    # about 10 cents
    uv run python experiments/slow-speech/slow_task.py measure                   # -> results.json
    uv run python experiments/slow-speech/slow_task.py build                     # the task, under data/
    uv run --env-file .env python experiments/slow-speech/slow_task.py push      # publishes it
    uv run --env-file .env python experiments/slow-speech/slow_task.py pull      # -> labels.json

Nothing in the task says which recording is which: files have names made from a digest, and the key,
which maps them back, stays beside the task folder. A key is never replaced.
"""

import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import time
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean, median
from typing import Any

import numpy as np

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parent / "phrases"), str(HERE.parent / "reference-voice")]

from goldset_task import LOUDNESS_DB, as_spoken, loudness  # noqa: E402
from hearing import as_written  # noqa: E402
from record import PAUSE, REQUEST, ROOT, SECOND, STORE, read, recognize, write  # noqa: E402

from mandarin_speech_coach import google_voices, pitch  # noqa: E402
from mandarin_speech_coach.audio import SAMPLE_RATE, decode, encode  # noqa: E402
from mandarin_speech_coach.errors import VoiceError  # noqa: E402
from mandarin_speech_coach.phrase import parse_phrase  # noqa: E402
from mandarin_speech_coach.reference import (  # noqa: E402
    RATE,
    References,
    ReferenceVoice,
    voice_named,
)

CONFIG = json.loads((HERE / "config.json").read_text("utf-8"))
PHRASES = [phrase for phrase, _ in CONFIG["phrases"]]
DIRECTIONS: dict[str, str] = CONFIG["directions"]
VOICES = [voice_named(id) for id in CONFIG["voices"]]
STRETCHED = "stretched"
OUTPUT = ROOT / "data/slow-speech"
LEDGER = OUTPUT / "takes.jsonl"
TASK = OUTPUT / "slow-speech"
KEY = OUTPUT / "key.json"
RESULTS = HERE / "results.json"
LABELS = HERE / "labels.json"
WAIT = (30, 60, 120, 240)
"""Seconds after a refusal."""


def slow(voice: ReferenceVoice, direction: str, phrase: str) -> Path:
    return OUTPUT / "flac" / f"{voice.id}-{direction}-{PHRASES.index(phrase):02}.flac"


def clear(voice: ReferenceVoice, phrase: str) -> Path:
    """What the app plays now."""

    def missing(*_: object) -> np.ndarray:
        raise LookupError(f"{phrase} by {voice.name} is not in the app.")

    store = References(STORE, missing)
    return store.sound(store.get(phrase, voice))


# ---------- recording -------------------------------------------------------------------------


def record() -> None:
    (OUTPUT / "flac").mkdir(parents=True, exist_ok=True)
    google_voices.login.headers()  # a wrong login ends it here, before anything is sent
    with ThreadPoolExecutor(len(VOICES)) as pool:
        for _ in pool.map(record_voice, VOICES):
            pass
    print(f"${spent():.3f}")


def spent() -> float:
    lines = LEDGER.read_text("utf-8").splitlines() if LEDGER.exists() else []
    return sum(json.loads(one)["cost"] for one in lines)


def record_voice(voice: ReferenceVoice) -> None:
    for direction, prompt in DIRECTIONS.items():
        for phrase in PHRASES:
            path = slow(voice, direction, phrase)
            if path.exists():
                continue
            if spent() + 0.02 > CONFIG["limit_dollars"]:
                raise SystemExit("The limit is reached.")
            began = time.monotonic()
            samples = ask(voice, prompt, phrase)
            cost = REQUEST + SECOND[voice.model] * samples.size / RATE
            row = {"voice": voice.id, "direction": direction, "phrase": phrase, "cost": cost}
            with LEDGER.open("a", encoding="utf-8") as file:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
            write(path, samples, RATE)
            time.sleep(max(0.0, PAUSE - (time.monotonic() - began)))


def ask(voice: ReferenceVoice, prompt: str, phrase: str) -> np.ndarray:
    for wait in (*WAIT, None):
        try:
            syllables = parse_phrase(phrase)
            return google_voices.speak(phrase, syllables, None, voice.called, voice.model, prompt)
        except VoiceError as error:
            if wait is None or error.status in (400, 401, 403):
                raise
            print(f"{voice.name}: {str(error)[:80]} Waits {wait} s.", flush=True)
            time.sleep(wait)
    raise AssertionError


# ---------- measuring -------------------------------------------------------------------------


def shape(samples: np.ndarray, rate: int) -> tuple[float, int]:
    """The seconds from the first sound to the last, and the silent gaps between them."""
    step = rate // 100
    heights = np.abs(samples[: samples.size // step * step].reshape(-1, step)).max(axis=1)
    loud = np.flatnonzero(heights > heights.max() * 10 ** (-CONFIG["gap_decibels"] / 20))
    gaps = np.diff(loud) - 1
    return float(loud[-1] - loud[0] + 1) / 100, int((gaps >= CONFIG["gap_seconds"] * 100).sum())


def measure() -> None:
    files = {
        f"{voice.id}|{way}|{phrase}": clear(voice, phrase)
        if way == "clear"
        else slow(voice, way, phrase)
        for voice in VOICES
        for way in ("clear", *DIRECTIONS)
        for phrase in PHRASES
    }
    heard = recognize({str(at): file for at, file in enumerate(files.values())})
    rows: list[dict[str, Any]] = []
    tracks: dict[tuple[str, str], list[pitch.Track]] = {}
    for at, (name, file) in enumerate(files.items()):
        voice, way, phrase = name.split("|")
        samples = decode(file.read_bytes())
        seconds, gaps = shape(samples, SAMPLE_RATE)
        tracks.setdefault((voice, way), []).append(pitch.extract(samples))
        rows.append(
            {
                "voice": voice,
                "way": way,
                "phrase": phrase,
                "seconds": round(seconds, 2),
                "gaps": gaps,
                "heard": heard[str(at)],
                "doubted": not as_written(phrase, heard[str(at)]),
            }
        )
    summary = [
        {**summarized(rows, voice.id, way), "pitch": hertz(tracks[voice.id, way])}
        for voice in VOICES
        for way in ("clear", *DIRECTIONS)
    ]
    chosen = {voice.id: listened_to(summary, voice.id) for voice in VOICES}
    found = {"summary": summary, "listened_to": chosen, "takes": rows}
    RESULTS.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for one in summary:
        print(one)
    print(chosen, f"${spent():.3f}")


def hertz(tracks: list[pitch.Track]) -> list[float]:
    voice = pitch.measure_voice(tracks)
    assert voice
    return [round(one, 1) for one in (voice.median, voice.lowest, voice.highest)]


def summarized(rows: list[dict[str, Any]], voice: str, way: str) -> dict[str, Any]:
    mine = [one for one in rows if one["voice"] == voice]
    usual = {one["phrase"]: one["seconds"] for one in mine if one["way"] == "clear"}
    these = [one for one in mine if one["way"] == way]
    return {
        "voice": voice,
        "way": way,
        "pace": round(median(one["seconds"] / usual[one["phrase"]] for one in these), 2),
        "gaps": sum(one["gaps"] for one in these),
        "doubted": sum(one["doubted"] for one in these),
    }


def listened_to(summary: list[dict[str, Any]], voice: str) -> list[str]:
    """The two best directions of a voice, by the rules."""
    left = [
        one
        for one in summary
        if one["voice"] == voice
        and one["way"] != "clear"
        and CONFIG["least_slow"] <= one["pace"] <= CONFIG["most_slow"]
        and one["doubted"] <= CONFIG["most_doubted"]
    ]
    wanted = 1 / CONFIG["stretched"]
    left.sort(key=lambda one: (one["doubted"] + one["gaps"], abs(one["pace"] - wanted)))
    return [one["way"] for one in left[:2]]


# ---------- the listening ---------------------------------------------------------------------


def convert(source: Path, target: Path, speed: float) -> None:
    """Equal loudness, and the same silence before and after it once it plays at its speed."""
    trim = "silenceremove=start_periods=1:start_threshold=-50dB"
    level = f"volume={LOUDNESS_DB - loudness(source):.2f}dB"
    # Bluetooth headphones swallow the first moment of a short sound.
    around = f"adelay={round(350 * speed)},apad=pad_dur={0.3 * speed}"
    command = ["ffmpeg", "-v", "error", "-y", "-i", str(source)]
    command += ["-af", f"{level},{trim},areverse,{trim},areverse,{around}"]
    command += ["-ac", "1", "-ar", "44100", "-c:a", "aac", "-b:a", "96k", str(target)]
    subprocess.run(command, check=True)


def build() -> None:
    if KEY.exists():
        sys.exit("The key exists. Without it answers cannot be read, so it is not replaced.")
    chosen = json.loads(RESULTS.read_text("utf-8"))["listened_to"]
    shutil.rmtree(TASK, ignore_errors=True)
    (TASK / "data").mkdir(parents=True)
    shutil.copytree(HERE / "goldset_ui", TASK / "ui")
    key: dict[str, Any] = {}

    def clip(voice: ReferenceVoice, way: str, phrase: str) -> dict[str, Any]:
        speed = CONFIG["stretched"] if way == STRETCHED else 1
        if way == STRETCHED:
            source = clear(voice, phrase)
        else:
            # Packed as the app packs its recordings, or the two would differ in that too.
            source = slow(voice, way, phrase).with_suffix(".ogg")
            source.write_bytes(encode(read(slow(voice, way, phrase)), RATE))
        name = hashlib.sha256(f"{CONFIG['seed']}".encode() + source.read_bytes()).hexdigest()
        name = f"data/{name[:14]}.m4a"
        if name not in key:
            key[name] = way
            convert(source, TASK / name, speed)
        return {"clip": name, "speed": speed}

    rng = random.Random(CONFIG["seed"])
    first = [(voice, phrase, False) for voice in VOICES for phrase in PHRASES]
    rng.shuffle(first)
    half = len(first) // 2
    again = [(voice, phrase, True) for voice, phrase, _ in first[: CONFIG["repeated_screens"]]]
    late = first[half:] + again
    rng.shuffle(late)
    items = []
    for number, (voice, phrase, repeat) in enumerate(first[:half] + late):
        ways = [STRETCHED, *chosen[voice.id]]
        rng.shuffle(ways)
        name = hashlib.sha256(f"{CONFIG['seed']}-{number}".encode()).hexdigest()[:12]
        key[name] = {"voice": voice.id, "phrase": phrase, "repeat": repeat}
        clips = [clip(voice, way, phrase) for way in ways]
        items.append({"id": name, "syllables": as_spoken(phrase), "clips": clips})
    about = {
        "id": TASK.name,
        "title": "Mandarin: slow recordings",
        "description": "Which slow recording is the best one to repeat?",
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


def goldset(*arguments: str) -> None:
    subprocess.run([os.environ["GOLDSET"], *arguments], check=True)


def pull() -> None:
    folder = OUTPUT / "labels"
    goldset("pull", TASK.name, "--to", str(folder))
    key = json.loads(KEY.read_text("utf-8"))
    latest = json.loads((folder / f"{TASK.name}.latest.json").read_text("utf-8"))
    answers = []
    for name, event in latest.items():
        if event["status"] != "done":
            continue
        value = event["value"]
        ways = {letter: key[one] for letter, one in zip("ABC", value["shown"], strict=False)}
        answers.append(
            {
                **key[name],
                "marks": {ways[letter]: mark for letter, mark in value["marks"].items()},
                "wrong": [ways[letter] for letter in value.get("wrong", {})],
                "apart": [ways[letter] for letter in value.get("apart", {})],
                "note": value.get("note"),
            }
        )
    LABELS.write_text(json.dumps(answers, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(answers)} answers")
    if any(not one["repeat"] for one in answers) and any(one["repeat"] for one in answers):
        for voice in VOICES:
            print(voice.name, decide(answers, voice.id))


def decide(answers: Sequence[dict[str, Any]], voice: str) -> dict[str, Any]:
    """By the rule `wins`. The difference on repeated screens is that of both voices together."""
    first = {(one["voice"], one["phrase"]): one for one in answers if not one["repeat"]}
    twice = [
        abs(mark - first[one["voice"], one["phrase"]]["marks"][way])
        for one in answers
        if one["repeat"] and (one["voice"], one["phrase"]) in first
        for way, mark in one["marks"].items()
    ]
    mine = [one for (speaker, _), one in first.items() if speaker == voice]
    marks = {way: mean(one["marks"][way] for one in mine) for way in mine[0]["marks"]}
    faults = {
        way: [sum(way in one[fault] for one in mine) for fault in ("wrong", "apart")]
        for way in marks
    }
    varies = mean(twice)
    better = [
        way
        for way in marks
        if way != STRETCHED
        and marks[way] - marks[STRETCHED] > varies
        and all(a <= b for a, b in zip(faults[way], faults[STRETCHED], strict=True))
    ]
    wins = max(better, key=lambda way: marks[way]) if better else None
    return {"marks": marks, "wrong_apart": faults, "varies": varies, "wins": wins}


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("stage", choices=("record", "measure", "build", "push", "pull"))
    stage = parser.parse_args(arguments).stage
    if stage == "push":
        goldset("push", str(TASK))
    else:
        {"record": record, "measure": measure, "build": build, "pull": pull}[stage]()


if __name__ == "__main__":
    main()
