"""The owner's blind listening, as a task in Goldset (https://github.com/anton-dergunov/goldset).

    export GOLDSET=<path to goldset>/bin/goldset
    uv run python experiments/reference-voice/goldset_task.py build   # the task folder, under data/
    uv run python experiments/reference-voice/goldset_task.py push    # publishes what was built
    uv run python experiments/reference-voice/goldset_task.py pull    # answers -> labels.json

With `--task slow` the second listening: local voices that are slow by nature.

Nothing in a task says which voice is which: files have names made from a digest, and the key, which
maps them back, stays beside the task folder. A key is never replaced.
"""

import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from reference_run import (  # noqa: E402
    CONFIG,
    LABELS,
    LABELS_SLOW,
    OUTPUT,
    PHRASES,
    SOUND,
    final_rows,
    finalists,
    left_over,
    listened_to,
)

from mandarin_speech_coach import audio  # noqa: E402
from mandarin_speech_coach.phrase import parse_phrase  # noqa: E402
from mandarin_speech_coach.pinyin import with_tone_mark  # noqa: E402

GOLDSET = OUTPUT / "goldset"
VOICES = [(system, voice) for system, voice in CONFIG["slow_voices"]["voices"]]
"""Of the second listening. The first one was asked about in the first listening already."""
SEED = CONFIG["seed"]
LOUDNESS_DB = -20.0


@dataclass(frozen=True)
class Task:
    id: str
    key: str
    labels: Path
    title: str
    description: str

    @property
    def folder(self) -> Path:
        return GOLDSET / self.id


TASKS = {
    "voices": Task(
        "reference-voice",
        "key.json",
        LABELS,
        "Mandarin: which voice to learn from?",
        "Short phrases, each in several voices. Mark how gladly you would learn from each one.",
    ),
    "slow": Task(
        "reference-voice-slow",
        "key-slow.json",
        LABELS_SLOW,
        "Mandarin: which man to learn from?",
        "Short phrases, each in four voices. Mark how gladly you would learn from each one.",
    ),
}


def as_spoken(phrase: str) -> list[list[str]]:
    return [
        [one.character, with_tone_mark(f"{one.pinyin[:-1]}{one.spoken[0]}")]
        for one in parse_phrase(phrase)
    ]


def screens() -> list[dict[str, Any]]:
    """One phrase in the best voice of each system. Some come again in the second half."""
    first = []
    for group in ("women", "men"):
        chosen = finalists(group)
        for number in CONFIG["listening"][f"phrases_for_{group}"]:
            first.append(
                {"group": group, "phrase": number, "sounds": [one[number] for one in chosen]}
            )
    return in_order(first, CONFIG["listening"]["repeated_screens"])


def slow_screens() -> list[dict[str, Any]]:
    """One phrase in each voice of the second listening."""
    spec = CONFIG["slow_voices"]
    first = [
        {
            "group": "men",
            "phrase": number,
            "sounds": [final_rows(1)[system, voice, number]["sound"] for system, voice in VOICES],
        }
        for number in spec["phrases"]
    ]
    return in_order(first, spec["repeated_screens"])


def in_order(first: list[dict[str, Any]], repeated: int) -> list[dict[str, Any]]:
    """Mixed, and some of the first half again in the second."""
    rng = random.Random(SEED)
    rng.shuffle(first)
    again = first[: len(first) // 2][:repeated]
    late = [*first[len(first) // 2 :], *({**one, "repeat": True} for one in again)]
    rng.shuffle(late)
    return [*first[: len(first) // 2], *late]


def questions(voices: list[tuple[str, str]]) -> list[tuple[str, int]]:
    """The syllables that our check still doubts, among as many that it does not."""
    doubts = left_over(voices)
    rng = random.Random(SEED)
    fine = [
        (row["sound"], at)
        for system, voice in voices
        for number in range(1, len(PHRASES) - 1)
        for row in [final_rows(1)[system, voice, number]]
        if not row["flags"]
        for at in range(len(row["heard"]))
    ]
    found = doubts + rng.sample(fine, len(doubts))
    rng.shuffle(found)
    return found


def loudness(path: Path) -> float:
    """Of the speech alone, in decibels: pauses and quiet ends do not count."""
    samples = audio.load(path).samples
    steps = np.sqrt(np.mean(samples[: samples.size // 320 * 320].reshape(-1, 320) ** 2, axis=1))
    speech = steps[steps > steps.max() / 10]
    return float(10 * np.log10(np.mean(speech**2)))


def convert(source: Path, target: Path) -> None:
    """Equal loudness for all, and AAC, because Safari does not play everything."""
    # Silence at both ends differs from system to system, and would give them away.
    trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.12"
    # `loudnorm` is up to 5 dB off on one or two syllables, and louder sounds better.
    level = f"volume={LOUDNESS_DB - loudness(source):.2f}dB"
    command = ["ffmpeg", "-v", "error", "-y", "-i", str(source)]
    command += ["-af", f"{level},{trim},areverse,{trim},areverse", "-ac", "1", "-ar", "44100"]
    subprocess.run([*command, "-c:a", "aac", "-b:a", "96k", str(target)], check=True)


def build(task: Task) -> None:
    folder, slow = task.folder, task is TASKS["slow"]
    if (GOLDSET / task.key).exists():
        sys.exit(
            f"{task.key} exists. Without it the answers cannot be read, so it is not replaced."
        )
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "data").mkdir(parents=True)
    shutil.copytree(HERE / "goldset_ui", folder / "ui")
    key: dict[str, Any] = {}

    def add(sound: str) -> str:
        # Goldset keeps a file for ever under its name, so another content needs another name.
        content = f"{SEED}{LOUDNESS_DB}".encode() + (SOUND / sound).read_bytes()
        name = f"data/{hashlib.sha256(content).hexdigest()[:14]}.m4a"
        if name not in key:
            key[name] = sound
            convert(SOUND / sound, folder / name)
        return name

    items: list[dict[str, Any]] = []
    for number, one in enumerate(slow_screens() if slow else screens()):
        sounds = list(one["sounds"])
        random.Random(f"{SEED}-{number}").shuffle(sounds)
        name = hashlib.sha256(f"{SEED}-{number}-{one['phrase']}".encode()).hexdigest()[:12]
        key[name] = {part: one.get(part, False) for part in ("group", "phrase", "repeat")}
        clips = [add(sound) for sound in sounds]
        shown = as_spoken(PHRASES[one["phrase"]])
        items.append({"id": name, "kind": "compare", "syllables": shown, "clips": clips})
    for sound, at in questions(VOICES[1:] if slow else listened_to()):
        number = int(Path(sound).name.split("-")[0])
        name = hashlib.sha256(f"{SEED}-check-{sound}-{at}".encode()).hexdigest()[:12]
        key[name] = {"check": sound, "syllable": at}
        shown = as_spoken(PHRASES[number])
        items.append(
            {"id": name, "kind": "check", "syllables": shown, "clips": [add(sound)], "asked": at}
        )
    about = {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "source_repo": "mandarin-speech-coach",
        "state": "active",
        "order": "file",
        "created": "2026-12-29",
    }
    (folder / "task.json").write_text(json.dumps(about, ensure_ascii=False, indent=1), "utf-8")
    lines = "".join(json.dumps(one, ensure_ascii=False) + "\n" for one in items)
    (folder / "items.jsonl").write_text(lines, "utf-8")
    (GOLDSET / task.key).write_text(json.dumps(key, ensure_ascii=False, indent=1), "utf-8")
    print(f"{len(items)} screens, {sum(len(one['clips']) for one in items)} clips")


def goldset(*arguments: str) -> None:
    subprocess.run([os.environ["GOLDSET"], *arguments], check=True)


def pull(task: Task) -> None:
    """The latest answers, with the names of the voices in place of the letters."""
    folder = GOLDSET / "labels"
    goldset("pull", task.id, "--to", str(folder))
    key = json.loads((GOLDSET / task.key).read_text("utf-8"))
    latest = json.loads((folder / f"{task.id}.latest.json").read_text("utf-8"))
    answers = []
    for name, event in latest.items():
        if event["status"] != "done":
            continue
        value = event["value"]
        sounds = {
            letter: key[clip] for letter, clip in zip("ABCDEFG", value["shown"], strict=False)
        }
        row = {"screen": name, **key[name], "note": value.get("note")}
        if "answer" in value:
            row["answer"] = value["answer"]
        else:
            row["marks"] = {sounds[letter]: mark for letter, mark in value["marks"].items()}
            row["wrong"] = [sounds[letter] for letter in value.get("wrong", {})]
        answers.append(row)
    text = json.dumps(answers, ensure_ascii=False, indent=1) + "\n"
    task.labels.write_text(text, "utf-8")
    print(f"{len(answers)} answers in {task.labels.name}")


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("stage", choices=("build", "push", "pull"))
    parser.add_argument("--task", choices=TASKS, default="voices")
    options = parser.parse_args(arguments)
    task = TASKS[options.task]
    if options.stage == "push":
        goldset("push", str(task.folder))
    else:
        {"build": build, "pull": pull}[options.stage](task)


if __name__ == "__main__":
    main()
