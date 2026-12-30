"""The owner listens to the recordings that a program doubts, as a task in Goldset
(https://github.com/anton-dergunov/goldset).

    export GOLDSET=<path to goldset>/bin/goldset
    uv run --env-file .env python experiments/phrases/listen_task.py record  # the references
    uv run --env-file .env python experiments/phrases/listen_task.py build   # the folder, under data/
    uv run --env-file .env python experiments/phrases/listen_task.py push    # publishes it
    uv run --env-file .env python experiments/phrases/listen_task.py pull    # answers -> labels.json

Asked are the phrases that failed all three takes, all short ones that passed Qwen but not Whisper alone
(`data/phrases/whisper/`), and some that both heard right, to see what the programs miss. To compare
with, each has two references of voices that are told the pinyin, Kokoro's if they are good, and the
other Gemini voice.
"""

import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import time
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torchaudio
from hearing import as_written
from joined import Clip, check, results
from opencc import OpenCC
from record import OUTPUT, STORE, VOICES, Takes, recognize, write

from mandarin_speech_coach.audio import SAMPLE_RATE, decode
from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase
from mandarin_speech_coach.phrases import collection
from mandarin_speech_coach.pinyin import with_tone_mark
from mandarin_speech_coach.reference import RATE, References, ReferenceVoice, speak, voice_named

HERE = Path(__file__).parent
TASK = OUTPUT / "listen" / "phrases-doubted"
KEY = OUTPUT / "listen" / "key.json"
COMPARE = OUTPUT / "listen" / "compare"
TOLD = ("kokoro-052", "kokoro-078", "wavenet-c", "wavenet-a")
"""To compare with: a man and a woman of Kokoro and of WaveNet. All are told the pinyin."""
WHY = ("failed", "both", "alone", "joined", "control")
"""Failed three takes; doubted by Whisper alone and joined; only alone; only joined; by nobody."""
CONTROLS = 24
SEED = 11


def slowly(phrase: str, syllables: Sequence[PhraseSyllable], voice: ReferenceVoice) -> np.ndarray:
    if voice.runs == "google":
        time.sleep(0.3)
    return speak(phrase, syllables, voice)


def shown(phrase: str) -> list[list[str]]:
    return [
        [one.character, with_tone_mark(f"{one.pinyin[:-1]}{one.spoken[0]}")]
        for one in parse_phrase(phrase)
    ]


def whisper() -> dict[str, str]:
    lines = (OUTPUT / "whisper/jobs-whisper.jsonl").read_text("utf-8").splitlines()
    simplified = OpenCC("t2s").convert
    return {one["id"]: simplified(one["text"]) for one in map(json.loads, lines)}


def chosen(takes: Takes) -> list[dict[str, Any]]:
    """What to ask: phrase, voice, why, and the takes. Those that fewest programs heard right come
    first, so that the listening can stop at any time. To choose anew, delete `key.json`."""
    second = whisper()
    heard = results("takes-1-2") | results("takes-3-99")
    joined = {id: good for id, (good, _) in heard.items()}
    groups: dict[str, list[dict[str, Any]]] = {why: [] for why in WHY}
    for phrase in takes.phrases:
        for voice in VOICES:
            # Left out are takes that Google refused or that cannot be the phrase.
            rows = [row for row in takes.of(phrase, voice) if row["id"] and not row["wrong"]]
            if not rows:
                continue
            if takes.stored(phrase, voice):
                rows = [next(row for row in rows if takes.good(row))]
                id = rows[0]["id"]
                if id not in second or id not in joined:
                    continue
                alone = as_written(phrase, second[id])
                together = joined[id]
                why = {
                    (True, True): "control",
                    (False, True): "alone",
                    (True, False): "joined",
                }.get((alone, together), "both")
            else:
                why = "failed"
            groups[why].append({"phrase": phrase, "voice": voice, "why": why, "rows": rows})
    print({why: len(found) for why, found in groups.items()})
    if KEY.exists():
        # Published, and perhaps half answered: the same questions in the same order.
        of = {(one["phrase"], one["voice"].id): one for found in groups.values() for one in found}
        asked = json.loads(KEY.read_text("utf-8")).values()
        return [of[one["phrase"], one["voice"]] for one in asked]
    rng = random.Random(SEED)
    controls = rng.sample(groups["control"], CONTROLS)
    first = groups["failed"] + groups["both"] + controls[: CONTROLS // 2]
    then = groups["alone"] + groups["joined"] + controls[CONTROLS // 2 :]
    rng.shuffle(first)
    rng.shuffle(then)
    return first + then


def record(voices: Sequence[str]) -> None:
    """The references, in a folder of their own."""
    takes = Takes(OUTPUT, STORE, [one.text for one in collection()])
    store = References(COMPARE, slowly)
    for phrase in dict.fromkeys(one["phrase"] for one in chosen(takes)):
        for id in voices:
            store.get(phrase, voice_named(id))
    print("Recorded:", *voices)


def _bare(text: str) -> str:
    return text.strip(" 。，.,！？!?")


def _file(row: dict[str, Any]) -> Path:
    return OUTPUT / "flac" / f"{row['id']}.flac"


def references(phrases: Sequence[str]) -> dict[str, list[tuple[ReferenceVoice, Path, bool]]]:
    """Of each phrase the recordings to compare with, and whether two programs heard them right.

    Qwen hears each alone, because the joined check forgives a sound too many, and that is what
    Kokoro often adds to a single syllable."""
    store = References(COMPARE, slowly)
    clips, voices = {}, {}
    for phrase in phrases:
        for voice in map(voice_named, TOLD):
            made = store.get(phrase, voice)
            if made.voice != voice.id:
                continue
            file = COMPARE / f"{made.id}.flac"
            if not file.exists():
                sound = torch.from_numpy(decode(store.sound(made).read_bytes()))
                raised = torchaudio.functional.resample(sound, SAMPLE_RATE, RATE).numpy()
                write(file, (raised.clip(-1, 1) * 32_767).astype(np.int16), RATE)
            clips[made.id] = Clip(made.id, phrase, file, voice.id)
            voices[made.id] = voice
    known = OUTPUT / "listen" / "references-qwen.json"
    heard = json.loads(known.read_text("utf-8")) if known.exists() else {}
    if new := {id: one.file for id, one in clips.items() if id not in heard}:
        heard |= recognize(new)
        known.write_text(json.dumps(heard, ensure_ascii=False), "utf-8")
    joined = check(list(clips.values()), "references")
    found: dict[str, list[tuple[ReferenceVoice, Path, bool]]] = {one: [] for one in phrases}
    good: Counter[str] = Counter()
    for id, one in clips.items():
        fine = as_written(one.phrase, heard[id]) and joined[id][0]
        good[f"{one.speaker}, {min(3, len(parse_phrase(one.phrase)))}"] += fine
        found[one.phrase].append((voices[id], one.file, fine))
    print("References heard as written, by syllables:", dict(sorted(good.items())))
    return found


def build() -> None:
    takes = Takes(OUTPUT, STORE, [one.text for one in collection()])
    meanings = {one.text: one.meaning for one in collection()}
    second = whisper()
    store = References(STORE)
    asked = chosen(takes)
    told = references(list(dict.fromkeys(one["phrase"] for one in asked)))
    shutil.rmtree(TASK, ignore_errors=True)
    (TASK / "data").mkdir(parents=True)
    shutil.copytree(HERE / "goldset_ui", TASK / "ui")

    def clip(source: Path) -> str:
        # Goldset keeps a file for ever under its name.
        name = f"data/{hashlib.sha256(source.read_bytes()).hexdigest()[:14]}.m4a"
        if not (TASK / name).exists():
            # Bluetooth headphones swallow the first moment of a short sound.
            command = ["ffmpeg", "-v", "error", "-y", "-i", str(source), "-ar", "44100", "-ac", "1"]
            command += ["-af", "adelay=250,apad=pad_dur=0.2", "-c:a", "aac", "-b:a", "96k"]
            subprocess.run([*command, str(TASK / name)], check=True)
        return name

    doubtful = {(one["phrase"], one["voice"].id) for one in asked if one["why"] == "both"}
    items, key = [], {}
    for one in asked:
        phrase, voice, rows = one["phrase"], one["voice"], one["rows"]
        name = hashlib.sha256(" ".join(row["id"] for row in rows).encode()).hexdigest()[:12]
        heard = [[takes.heard.get(row["id"], ""), second.get(row["id"], "")] for row in rows]
        key[name] = {"phrase": phrase, "voice": voice.id, "why": one["why"]}
        key[name] |= {"takes": [row["id"] for row in rows], "heard": heard}
        fine = [(two.name, file) for two, file, good in told[phrase] if good][:2]
        doubted = [
            (f"{two.name} (doubted too)", file)
            for two, file, good in told[phrase][::-1]
            if not good
        ]
        fine += doubted[: 2 - len(fine)]
        others = [{"name": name, "clip": clip(file)} for name, file in fine]
        other = next(two for two in VOICES if two is not voice)
        if takes.stored(phrase, other) and (phrase, other.id) not in doubtful:
            others.append({"name": other.name, "clip": clip(store.sound(store.get(phrase, other)))})
        items.append(
            {
                "id": name,
                "syllables": shown(phrase),
                "meaning": meanings[phrase],
                "takes": [clip(_file(row)) for row in rows],
                "heard": [
                    " / ".join(dict.fromkeys(filter(None, map(_bare, two)))) for two in heard
                ],
                "others": others,
            }
        )
    about = {
        "id": TASK.name,
        "title": "Mandarin: doubted recordings",
        "description": "Which recording says the phrase as written?",
        "source_repo": "mandarin-speech-coach",
        "state": "active",
        "order": "file",
        "created": time.strftime("%Y-%m-%d"),
    }
    (TASK / "task.json").write_text(json.dumps(about, ensure_ascii=False, indent=1), "utf-8")
    lines = "".join(json.dumps(one, ensure_ascii=False) + "\n" for one in items)
    (TASK / "items.jsonl").write_text(lines, "utf-8")
    KEY.write_text(json.dumps(key, ensure_ascii=False, indent=1), "utf-8")
    print(f"{len(items)} questions")


def goldset(*arguments: str) -> None:
    subprocess.run([os.environ["GOLDSET"], *arguments], check=True)


def pull() -> None:
    folder = OUTPUT / "listen" / "labels"
    goldset("pull", TASK.name, "--to", str(folder))
    key = json.loads(KEY.read_text("utf-8"))
    latest = json.loads((folder / f"{TASK.name}.latest.json").read_text("utf-8"))
    answers = [
        {**key[name], "status": event["status"], **event["value"]}
        for name, event in latest.items()
        if event["status"] in ("done", "flag") and name in key
    ]
    text = json.dumps(answers, ensure_ascii=False, indent=1) + "\n"
    (HERE / "labels.json").write_text(text, "utf-8")
    print(f"{len(answers)} answers")


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("stage", choices=("record", "build", "push", "pull"))
    parser.add_argument("--voices", nargs="+", default=TOLD, help="for `record`")
    given = parser.parse_args(arguments)
    stage = given.stage
    if stage == "push":
        goldset("push", str(TASK))
    elif stage == "record":
        record(given.voices)
    else:
        {"build": build, "pull": pull}[stage]()


if __name__ == "__main__":
    main()
