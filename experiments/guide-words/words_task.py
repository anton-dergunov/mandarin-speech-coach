"""The owner listens to the example words of the guide, as a task in Goldset
(https://github.com/anton-dergunov/goldset).

    export GOLDSET=<path to goldset>/bin/goldset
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
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from mandarin_speech_coach.phrase import parse_phrase
from mandarin_speech_coach.pinyin import with_tone_mark
from mandarin_speech_coach.reference import VOICES, References

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
GUIDE = ROOT / "web/src/guide/guide.json"
OUTPUT = ROOT / "data/guide-words"
TASK = OUTPUT / "guide-words"
KEY = OUTPUT / "key.json"
SEED = 15
CONTROLS = 12


def shown(word: str) -> list[list[str]]:
    return [
        [one.character, with_tone_mark(f"{one.pinyin[:-1]}{one.spoken[0]}")]
        for one in parse_phrase(word)
    ]


def build() -> None:
    found = json.loads((HERE / "results.json").read_text("utf-8"))
    doubts = {one["word"]: one["doubted"] for one in found}
    shutil.rmtree(TASK, ignore_errors=True)
    (TASK / "data").mkdir(parents=True)
    shutil.copytree(HERE / "goldset_ui", TASK / "ui")
    guide = json.loads(GUIDE.read_text("utf-8"))
    store = References(ROOT / "data/references")

    def clip(word: str) -> str:
        source = store.sound(store.get(word, VOICES[0]))
        # Goldset keeps a file for ever under its name.
        name = f"data/{hashlib.sha256(source.read_bytes()).hexdigest()[:14]}.m4a"
        if not (TASK / name).exists():
            command = ["ffmpeg", "-v", "error", "-y", "-i", str(source), "-ar", "44100"]
            # Bluetooth headphones swallow the first moment of a short sound.
            command += ["-af", "adelay=250,apad=pad_dur=0.2", "-c:a", "aac", "-b:a", "96k"]
            subprocess.run([*command, str(TASK / name)], check=True)
        return name

    rng = random.Random(SEED)
    doubted = [word for word, doubt in doubts.items() if doubt]
    fine = rng.sample([word for word, doubt in doubts.items() if not doubt], CONTROLS)
    checked = doubted + fine
    rng.shuffle(checked)
    items: list[dict[str, Any]] = []
    key: dict[str, Any] = {}
    for word in checked:
        file = clip(word)
        name = f"word-{hashlib.sha256((word + file).encode()).hexdigest()[:10]}"
        key[name] = {"word": word, "doubted": doubts[word]}
        meaning = guide["words"][word]["meaning"]
        items.append({"id": name, "kind": "word", "words": [shown(word)], "clips": [file]})
        items[-1]["meaning"] = meaning
    for pair in guide["pairs"]:
        words = pair["words"]
        files = [clip(word) for word in words]
        name = f"pair-{hashlib.sha256(''.join([*words, *files]).encode()).hexdigest()[:10]}"
        key[name] = {"pair": words, "between": pair["between"]}
        items.append({"id": name, "kind": "pair", "words": [shown(one) for one in words]})
        items[-1] |= {"clips": files, "between": pair["between"], "tell": pair["tell"]}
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
    parser.add_argument("stage", choices=("build", "push", "pull"))
    stage = parser.parse_args(arguments).stage
    if stage == "push":
        goldset("push", str(TASK))
    else:
        {"build": build, "pull": pull}[stage]()


if __name__ == "__main__":
    main()
