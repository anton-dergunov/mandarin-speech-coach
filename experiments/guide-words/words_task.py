"""The owner listens to the example words of the guide, as a task in Goldset
(https://github.com/anton-dergunov/goldset).

    export GOLDSET=<path to goldset>/bin/goldset
    uv run --env-file .env python experiments/guide-words/words_task.py record   # to compare with
    uv run python experiments/guide-words/words_task.py build   # the folder, under data/
    uv run python experiments/guide-words/words_task.py push    # publishes it
    uv run python experiments/guide-words/words_task.py pull    # answers -> labels.json

`results.json` says what a recognizer heard in each word. Which words it doubted stays in the key, beside
the task folder. The recordings are those that the app plays.
"""

import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from mandarin_speech_coach import audio
from mandarin_speech_coach.errors import VoiceError
from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase
from mandarin_speech_coach.pinyin import with_tone_mark
from mandarin_speech_coach.reference import (
    FALLBACK,
    References,
    ReferenceVoice,
    speak,
    voice_named,
)

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
GUIDE = ROOT / "web/src/guide/guide.json"
OUTPUT = ROOT / "data/guide-words"
TASK = OUTPUT / "guide-words"
KEY = OUTPUT / "key.json"
PHRASES = HERE / "phrases.json"
KORE = voice_named("gemini-kore")
"""The voice that is judged. It was the default then."""
OTHERS = {
    "Gemini 3.1": voice_named("gemini-charon"),
    "WaveNet": voice_named("wavenet-c"),
    "Chirp": voice_named("chirp-charon"),
}
"""Three more models, so that one can hear what they have in common. Not Kokoro: it is good at phrases,
but in most of its single syllables a recognizer hears something else."""
SEED = 15
CONTROLS = 12


def shown(word: str) -> list[list[str]]:
    return [
        [one.character, with_tone_mark(f"{one.pinyin[:-1]}{one.spoken[0]}")]
        for one in parse_phrase(word)
    ]


def syllable(word: str) -> str:
    """`da4` for 大, and nothing for a longer word: the people say single syllables."""
    found = parse_phrase(word)
    return found[0].pinyin.replace("ü", "v") if len(found) == 1 else ""


def loudness(path: Path) -> float:
    """Of the speech alone, in decibels."""
    samples = audio.load(path).samples
    steps = np.sqrt(np.mean(samples[: samples.size // 320 * 320].reshape(-1, 320) ** 2, axis=1))
    return float(10 * np.log10(np.mean(steps[steps > steps.max() / 10] ** 2)))


class GaveUp(Exception):
    """Not a `VoiceError`, for which `References` would let another voice speak."""


def patiently(
    phrase: str, syllables: Sequence[PhraseSyllable], voice: ReferenceVoice
) -> np.ndarray:
    """Within Google's limit per minute."""
    for _ in range(4 if voice.runs == "google" else 1):
        try:
            if voice.runs == "google":
                time.sleep(7 if voice.model.startswith("gemini") else 1)
            return speak(phrase, syllables, voice)
        except VoiceError as error:
            print(phrase, error, flush=True)
            if voice.runs == "google":
                time.sleep(30)
    raise GaveUp(phrase)


def compared() -> References:
    """Apart from the recordings of the app."""
    return References(OUTPUT / "compare", patiently)


def record() -> None:
    """What the owner compares with: each word by three other models, and phrases."""
    store = compared()
    guide = json.loads(GUIDE.read_text("utf-8"))
    phrases = json.loads(PHRASES.read_text("utf-8"))
    for word in [*phrases, *(word for pair in guide["pairs"] for word in pair["words"])]:
        for voice in OTHERS.values():
            store.get(word, voice)
    for one in phrases.values():
        store.get(one["phrase"], KORE)
        store.get(one["phrase"], FALLBACK)


def build() -> None:
    found = json.loads((HERE / "results.json").read_text("utf-8"))
    doubts = {one["word"]: one["doubted"] for one in found}
    shutil.rmtree(TASK, ignore_errors=True)
    (TASK / "data").mkdir(parents=True)
    shutil.copytree(HERE / "goldset_ui", TASK / "ui")
    guide = json.loads(GUIDE.read_text("utf-8"))
    phrases = json.loads(PHRASES.read_text("utf-8"))
    store = References(ROOT / "data/references")

    others = compared()

    def clip(source: Path, like: Path | None = None) -> str:
        """As loud as another recording, because the louder one of two sounds better."""
        change = 0.0 if like is None else round(loudness(like) - loudness(source), 1)
        # Goldset keeps a file for ever under its name.
        content = source.read_bytes() + (b"" if like is None else str(change).encode())
        name = f"data/{hashlib.sha256(content).hexdigest()[:14]}.m4a"
        if not (TASK / name).exists():
            command = ["ffmpeg", "-v", "error", "-y", "-i", str(source), "-ar", "44100", "-ac", "1"]
            # Bluetooth headphones swallow the first moment of a short sound.
            command += ["-af", f"volume={change}dB,adelay=250,apad=pad_dur=0.2"]
            subprocess.run([*command, "-c:a", "aac", "-b:a", "96k", str(TASK / name)], check=True)
        return name

    def judged(word: str) -> Path:
        return store.sound(store.get(word, KORE))

    def rows(words: list[str]) -> list[dict[str, Any]]:
        """The same words by a person, if the guide has them, and by the other models."""
        found = []
        people = [guide["recordings"].get(one) for one in map(syllable, words)]
        if all(people):
            files = [GUIDE.parent / "recordings" / one["file"] for one in people]
            found.append({"name": "A person", "files": files})
        for name, voice in OTHERS.items():
            files = [others.sound(others.get(word, voice)) for word in words]
            found.append({"name": name, "files": files})
        return [
            {
                "name": row["name"],
                "clips": [
                    clip(file, judged(word)) for file, word in zip(row["files"], words, strict=True)
                ],
            }
            for row in found
        ]

    rng = random.Random(SEED)
    doubted = [word for word, doubt in doubts.items() if doubt]
    fine = rng.sample([word for word, doubt in doubts.items() if not doubt], CONTROLS)
    checked = doubted + fine
    rng.shuffle(checked)
    items: list[dict[str, Any]] = []
    key: dict[str, Any] = {}
    for word in checked:
        file = clip(judged(word))
        name = f"word-{hashlib.sha256((word + file).encode()).hexdigest()[:10]}"
        key[name] = {"word": word, "doubted": doubts[word]}
        phrase, meaning = phrases[word]["phrase"], phrases[word]["meaning"]
        spoken = [others.sound(others.get(phrase, one)) for one in (KORE, FALLBACK)]
        first = phrase.index(word)
        items.append({"id": name, "kind": "word", "words": [shown(word)], "clips": [file]})
        items[-1] |= {"meaning": guide["words"][word]["meaning"], "others": rows([word])}
        items[-1]["phrase"] = {
            "syllables": shown(phrase),
            "marked": [first, first + len(word)],
            "meaning": meaning,
            "clips": [clip(one, judged(word)) for one in spoken],
        }
    for pair in guide["pairs"]:
        words = pair["words"]
        files = [clip(judged(word)) for word in words]
        name = f"pair-{hashlib.sha256(''.join([*words, *files]).encode()).hexdigest()[:10]}"
        key[name] = {"pair": words, "between": pair["between"]}
        items.append({"id": name, "kind": "pair", "words": [shown(one) for one in words]})
        items[-1] |= {"clips": files, "between": pair["between"], "tell": pair["tell"]}
        items[-1]["others"] = rows(words)
    about = {
        "id": "guide-words",
        "title": "Mandarin: the words of the guide",
        "description": "Is each word said as written, and is the difference in each pair heard?",
        "source_repo": "mandarin-speech-coach",
        "state": "active",
        "order": "file",
        "progress_by": "kind",
        "created": "2026-12-29",
    }
    (TASK / "task.json").write_text(json.dumps(about, ensure_ascii=False, indent=1), "utf-8")
    lines = "".join(json.dumps(one, ensure_ascii=False) + "\n" for one in items)
    (TASK / "items.jsonl").write_text(lines, "utf-8")
    KEY.write_text(json.dumps(key, ensure_ascii=False, indent=1), "utf-8")
    print(f"{len(doubted)} doubted, {len(fine)} others, {len(guide['pairs'])} pairs")


def goldset(*arguments: str) -> None:
    subprocess.run([os.environ["GOLDSET"], *arguments], check=True)


def pull() -> None:
    goldset("pull", TASK.name, "--to", str(OUTPUT / "labels"))
    key = json.loads(KEY.read_text("utf-8"))
    latest = json.loads((OUTPUT / "labels" / f"{TASK.name}.latest.json").read_text("utf-8"))
    answers = [
        {**key[name], "answer": event["value"]["answer"], "note": event["value"].get("note")}
        for name, event in latest.items()
        if event["status"] == "done" and name in key
    ]
    text = json.dumps(answers, ensure_ascii=False, indent=1) + "\n"
    (HERE / "labels.json").write_text(text, "utf-8")
    print(f"{len(answers)} answers")


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("stage", choices=("record", "build", "push", "pull"))
    stage = parser.parse_args(arguments).stage
    if stage == "push":
        goldset("push", str(TASK))
    else:
        {"record": record, "build": build, "pull": pull}[stage]()


if __name__ == "__main__":
    main()
