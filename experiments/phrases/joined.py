"""Whisper as a second check, on several recordings joined into one clip.

    uv run python experiments/phrases/joined.py                    # every take that the app has
    uv run python experiments/phrases/joined.py --syllables 1 2
    uv run python experiments/phrases/joined.py --set slow         # or clear-3.8

Alone, a single syllable gives Whisper too little to go by: it wrote "Punk" for 胖. Joined in random
order, with a pause between them, it mostly writes the right sounds, and the order gives no hint what a
wrong one should have been. The results are in `data/phrases/joined/`, and a run goes on where it was.
"""

import argparse
import json
import random
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np
import torch
import torchaudio
from hearing import number, without_r
from opencc import OpenCC
from pypinyin import Style, pinyin
from record import OUTPUT, RECOGNIZE, SETS, Takes, read, recorded, write

from mandarin_speech_coach.audio import SAMPLE_RATE
from mandarin_speech_coach.phrase import parse_phrase
from mandarin_speech_coach.pinyin import NEUTRAL_TONE, is_chinese
from mandarin_speech_coach.reference import RATE

FOLDER = OUTPUT / "joined"
GAP = 0.5
LONGEST = 24.0
"""Seconds. Whisper hears 30 at a time."""
MOST = 10
SEED = 5

Readings = set[str]


@dataclass(frozen=True)
class Clip:
    id: str
    phrase: str
    file: Path
    speaker: str
    """Only recordings of one speaker are joined."""


class Heard(NamedTuple):
    good: bool
    twice: bool
    """Said twice, which `good` forgives."""
    text: str
    """Of the whole group."""


def wanted(phrase: str) -> list[Readings]:
    """For each syllable what counts as right: `yi1`, `yi2`. For a neutral one every tone does, because
    the character that Whisper writes for it has a full one: 宜 in 便宜, 思 in 意思."""
    found = []
    for one in parse_phrase(without_r(phrase)):
        tones = {one.tone, *one.spoken}
        if NEUTRAL_TONE in tones:
            tones |= {1, 2, 3, 4}
        found.append({f"{one.pinyin[:-1]}{tone}" for tone in tones})
    return found


def judge(phrases: Sequence[str], heard: str) -> list[bool]:
    """For each phrase of a joined clip whether all of its syllables are in the text, in order."""
    parts = [wanted(one) for one in phrases]
    flat = [syllable for part in parts for syllable in part]
    found = _aligned(flat, _readings(flat, heard))
    good, at = [], 0
    for part in parts:
        good.append(all(found[at : at + len(part)]))
        at += len(part)
    return good


def twice(phrases: Sequence[str], heard: str) -> list[bool]:
    """For each phrase of a joined clip whether all of its syllables are there once more. Some of them can
    also belong to what a neighbour said too much."""
    parts = [wanted(one) for one in phrases]
    flat = [syllable for part in parts for syllable in part]
    have = _readings(flat, heard)
    once = _costs(flat, have)[-1, -1]
    found, at = [], 0
    for part in parts:
        at += len(part)
        again = _costs([*flat[:at], *part, *flat[at:]], have)[-1, -1]
        found.append(bool(again == once - len(part)))
    return found


def _readings(flat: list[Readings], heard: str) -> list[Readings]:
    """Of a character all readings that it can have. Numbers are read as fits best."""
    text = without_r(re.sub(r"(\d+)%", r"百分之\1", heard))
    pieces = re.split(r"(\d+)", text)
    for at, piece in enumerate(pieces):
        if piece.isdecimal() and piece.isascii():
            tried = ["".join([*pieces[:at], one, *pieces[at + 1 :]]) for one in number(piece)]
            costs = [_costs(flat, _of(one))[-1, -1] for one in tried]
            pieces[at] = number(piece)[int(np.argmin(costs))]
    return _of("".join(pieces))


def _of(text: str) -> list[Readings]:
    return [
        set(pinyin(one, Style.TONE3, heteronym=True, neutral_tone_with_five=True, v_to_u=True)[0])
        for one in text
        if is_chinese(one)
    ]


def _costs(want: list[Readings], have: list[Readings]) -> np.ndarray:
    """The fewest changes that make the beginnings of both equal."""
    costs = np.zeros((len(want) + 1, len(have) + 1), int)
    costs[:, 0], costs[0, :] = range(len(want) + 1), range(len(have) + 1)
    for a, one in enumerate(want, 1):
        for b, other in enumerate(have, 1):
            changed = costs[a - 1, b - 1] + (not one & other)
            costs[a, b] = min(changed, costs[a - 1, b] + 1, costs[a, b - 1] + 1)
    return costs


def _aligned(want: list[Readings], have: list[Readings]) -> list[bool]:
    costs, found = _costs(want, have), [False] * len(want)
    a, b = len(want), len(have)
    while a and b:
        same = bool(want[a - 1] & have[b - 1])
        if costs[a, b] == costs[a - 1, b - 1] + (not same):
            found[a - 1] = same
            a, b = a - 1, b - 1
        elif costs[a, b] == costs[a - 1, b] + 1:
            a -= 1
        else:
            b -= 1
    return found


def groups(clips: Sequence[tuple[Clip, float]]) -> list[list[Clip]]:
    """In random order, single words apart from phrases, and never longer than Whisper hears."""
    found: list[list[Clip]] = []
    kinds = sorted({(one.speaker, len(wanted(one.phrase)) > 2) for one, _ in clips})
    for speaker, long in kinds:
        mine = [
            (one, seconds)
            for one, seconds in clips
            if one.speaker == speaker and (len(wanted(one.phrase)) > 2) == long
        ]
        random.Random(SEED).shuffle(mine)
        length = LONGEST + 1
        for one, seconds in mine:
            if length + seconds + GAP > LONGEST or len(found[-1]) == MOST:
                found.append([])
                length = 0.0
            found[-1].append(one)
            length += seconds + GAP
    return found


def check(clips: Sequence[Clip], name: str) -> dict[str, Heard]:
    folder = FOLDER / name
    folder.mkdir(parents=True, exist_ok=True)
    kept = folder / "groups.json"
    of = {one.id: one for one in clips}
    joined: dict[str, list[str]] = json.loads(kept.read_text("utf-8")) if kept.exists() else {}
    # A group with a clip that is no longer asked for cannot be judged, so the others are heard again.
    done = {id for group in joined.values() if all(one in of for one in group) for id in group}
    new = [(one, read(one.file).size / RATE) for one in clips if one.id not in done]
    for group in groups(new):
        joined[f"{len(joined):04}"] = [one.id for one in group]
    kept.write_text(json.dumps(joined), "utf-8")
    texts = folder / "jobs-whisper.jsonl"
    heard = {one["id"] for one in _lines(texts)}
    jobs = []
    for id, members in joined.items():
        wav = folder / f"{id}.wav"
        if id not in heard and all(one in of for one in members):
            write(wav, _join([of[one].file for one in members]), SAMPLE_RATE)
            jobs.append({"id": id, "wav": str(wav)})
    if jobs:
        (folder / "jobs.json").write_text(json.dumps(jobs), "utf-8")
        command = ["nice", "-n", "15", "uv", "run", str(RECOGNIZE), "whisper", "jobs.json"]
        subprocess.run(command, check=True, cwd=folder)
        for one in jobs:
            Path(one["wav"]).unlink()
    return _results(folder, of)


def _results(folder: Path, of: dict[str, Clip]) -> dict[str, Heard]:
    kept = folder / "groups.json"
    joined = json.loads(kept.read_text("utf-8")) if kept.exists() else {}
    simplified = OpenCC("t2s").convert
    found: dict[str, Heard] = {}
    for one in _lines(folder / "jobs-whisper.jsonl"):
        members = [id for id in joined[one["id"]] if id in of]
        if len(members) == len(joined[one["id"]]):
            text = simplified(one["text"])
            phrases = [of[id].phrase for id in members]
            both = zip(members, judge(phrases, text), twice(phrases, text), strict=True)
            found |= {id: Heard(good, again, text) for id, good, again in both}
    return found


def results(name: str, takes: Takes) -> dict[str, Heard]:
    """What an earlier `check` of the takes found, without hearing anything again."""
    of = {one.id: one for one in published(takes)}
    return _results(FOLDER / name, of)


def _join(files: Sequence[Path]) -> np.ndarray:
    gap = np.zeros(round(GAP * RATE), np.float32)
    parts = [part for file in files for part in (read(file).astype(np.float32), gap)]
    sound = torch.from_numpy(np.concatenate(parts[:-1]))
    changed = torchaudio.functional.resample(sound, RATE, SAMPLE_RATE).numpy()
    return changed.clip(-32_768, 32_767).astype(np.int16)


def _lines(path: Path) -> list[dict[str, str]]:
    return (
        [json.loads(line) for line in path.read_text("utf-8").splitlines()] if path.exists() else []
    )


def published(takes: Takes) -> list[Clip]:
    """The take of each phrase that the app has."""
    found = []
    for phrase in takes.phrases:
        for voice in takes.voices:
            row = takes.in_app(phrase, voice)
            if row:
                file = takes.folder / "flac" / f"{row['id']}.flac"
                found.append(Clip(row["id"], phrase, file, voice.id))
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--syllables", type=int, nargs=2, default=(1, 99), metavar=("FROM", "TO"))
    parser.add_argument("--set", default="clear", choices=SETS, dest="name")
    given = parser.parse_args()
    takes = recorded(given.name)
    low, high = given.syllables
    clips = [one for one in published(takes) if low <= len(parse_phrase(one.phrase)) <= high]
    found = check(clips, f"{'takes' if given.name == 'clear' else given.name}-{low}-{high}")
    doubted = [one for one in clips if one.id in found and not found[one.id].good]
    print(f"{len(doubted)} of {len(found)} doubted")
    for one in doubted:
        print(f"  {one.speaker} {one.phrase}")
    again = [one for one in clips if one.id in found and found[one.id].twice]
    print(f"{len(again)} said twice")
    for one in again:
        print(f"  {one.speaker} {one.phrase}")


if __name__ == "__main__":
    main()
