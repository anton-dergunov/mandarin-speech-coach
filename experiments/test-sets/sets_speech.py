"""Phrases of people who simply talk, cut out of longer recordings. For testing only."""

import json
import os
import random
import re
import wave
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import sets_measure as measure
from sets_items import CONFIG, OUTPUT, ROOT, Item, simplify

from mandarin_speech_coach import audio
from mandarin_speech_coach.errors import SpeechCoachError
from mandarin_speech_coach.pinyin import is_chinese, read

Unit = tuple[int, int, float, float]
"""A word: where it begins and ends in the text, and in the recording in seconds."""

RATE = audio.SAMPLE_RATE
MARGIN = 0.1
"""Seconds kept around a phrase, but never more than half of the pause."""


# ---------- cutting ---------------------------------------------------------------------------


def place(text: str, words: Sequence[tuple[str, float, float]]) -> list[Unit]:
    """Where each word of an aligner stands in the text."""
    found, at = [], 0
    for word, start, end in words:
        if (here := text.find(word, at)) >= 0:
            at = here + len(word)
            found.append((here, at, start, end))
    return found


def cut(
    text: str, units: Sequence[Unit], silences: Sequence[audio.Stretch], longest: int
) -> list[tuple[str, float, float]]:
    """Phrases between pauses. One that is still too long is cut at its best other place.

    That is a new line of the caption, or else a short silence, near the middle. The silence may
    be no more than the closure of a consonant.
    """
    pause = CONFIG["youtube"]["phrase"]["cut_at_pause_seconds"]

    # A silence belongs to the nearest border only. Else a short word beside it is cut off twice.
    beside: dict[int, audio.Stretch] = {}
    for quiet in silences:
        gaps = {at: (units[at - 1][3] + units[at][2]) / 2 for at in range(1, len(units))}
        if not gaps:
            break
        nearest = min(gaps, key=lambda at: abs(gaps[at] - sum(quiet) / 2))
        touches = (
            quiet[0] < units[nearest][2] + MARGIN and quiet[1] > units[nearest - 1][3] - MARGIN
        )
        longer = (
            nearest not in beside or quiet[1] - quiet[0] > beside[nearest][1] - beside[nearest][0]
        )
        if touches and longer:
            beside[nearest] = quiet
    silence = beside.get

    def length(first: int, last: int) -> int:
        return sum(map(is_chinese, text[units[first][0] : units[last - 1][1]]))

    def divide(first: int, last: int) -> list[int]:
        if length(first, last) <= longest or last - first < 2:
            return []
        middle = length(first, last) / 2

        def worth(at: int) -> tuple[int, float]:
            new_line = bool(re.search(r"\W", text[units[at - 1][1] : units[at][0]]))
            kind = 2 if new_line else 1 if silence(at) else 0
            return kind, -abs(length(first, at) - middle)

        best = max(range(first + 1, last), key=worth)
        return [*divide(first, best), best, *divide(best, last)]

    long_pauses = [
        at
        for at in range(1, len(units))
        if (one := silence(at)) is not None and one[1] - one[0] >= pause
    ]
    borders = [0, *long_pauses, len(units)]
    for first, last in zip(borders[:-1], borders[1:], strict=True):
        borders = sorted({*borders, *divide(first, last)})
    phrases = []
    for first, last in zip(borders[:-1], borders[1:], strict=True):
        start, end = units[first][2] - MARGIN, units[last - 1][3] + MARGIN
        if first and (gap := silence(first)):
            start = max(sum(gap) / 2, gap[1] - MARGIN)
        elif first:
            start = units[first][2]
        if last < len(units) and (gap := silence(last)):
            end = min(sum(gap) / 2, gap[0] + MARGIN)
        elif last < len(units):
            end = units[last][2]
        phrases.append((text[units[first][0] : units[last - 1][1]], max(start, 0.0), end))
    return phrases


def background(samples: np.ndarray) -> float:
    """How far the quietest tenth lies below the loudest, in decibels."""
    steps = samples[: samples.size // 160 * 160].reshape(-1, 160)
    loudness = np.sort(np.sqrt(np.mean(steps**2, axis=1)) + 1e-6)
    tenth = max(1, loudness.size // 10)
    return float(20 * np.log10(loudness[-tenth:].mean() / loudness[:tenth].mean()))


def write_wave(path: Path, samples: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((samples.clip(-1, 1) * 32_767).astype("<i2").tobytes())


# ---------- YouTube ---------------------------------------------------------------------------


def youtube() -> list[Item]:
    """From the passages of the sister project, `spoken-usage-retrieval`. Downloads nothing."""
    config = CONFIG["youtube"]
    beside = os.environ.get("SPOKEN_USAGE", str(ROOT.parent / "spoken-usage-retrieval"))
    source = Path(beside) / "data" / "experiments" / "chinese-word-timing"
    aligned = {
        row["key"]: row.get("units") or []
        for row in map(json.loads, (source / "aligned-qwen.jsonl").read_text("utf-8").splitlines())
    }
    items: list[Item] = []
    dropped: Counter[str] = Counter()
    passages = json.loads((source / "items.json").read_text("utf-8"))["items"]
    for passage in passages:
        if passage["set"] != "passage" or passage["channel"] in config["left_out_channels"]:
            continue
        sound = audio.decode((source / passage["wav"]).read_bytes())
        found = audio.trim(sound, min_pause=0.06)
        silences = [(start + found.offset, end + found.offset) for start, end in found.silences]
        units = place(passage["text"], aligned[passage["id"]])
        if not units:
            dropped["passage without times"] += 1
            continue
        phrases = cut(passage["text"], units, silences, config["phrase"]["longest"])
        for number, (text, start, end) in enumerate(phrases):
            piece = sound[round(start * RATE) : round(end * RATE)]
            count = sum(map(is_chinese, text))
            if re.search(r"[A-Za-z0-9]", text):
                dropped["digits or Latin letters"] += 1
            elif count < config["phrase"]["shortest"]:
                dropped["too short"] += 1
            elif len(piece) < audio.MIN_SECONDS * RATE:
                dropped["the aligner found no time for it"] += 1
            elif background(piece) < config["background_db"]:
                dropped["loud background"] += 1
            else:
                name = f"{passage['id']}-{number}"
                path = OUTPUT / "youtube" / f"{name}.wav"
                write_wave(path, piece)
                taiwan = passage["channel"] in config["taiwan"]
                items.append(
                    {
                        "id": name,
                        "set": "youtube",
                        "text": "".join(filter(is_chinese, simplify(text))),
                        "speaker": passage["video"],
                        "voice": passage["id"],
                        "group": "Taiwan" if taiwan else "mainland",
                        "channel": passage["channel"],
                        "wav": str(path),
                    }
                )
    print(f"YouTube: {len(items)} phrases; dropped {dict(dropped)}")
    return items


# ---------- RAMC ------------------------------------------------------------------------------


def ramc() -> list[Item]:
    config = CONFIG["ramc"]
    folder = OUTPUT / "ramc"
    people = {}
    for line in (folder / "SPKINFO.txt").read_text("utf-8-sig").splitlines()[1:]:
        _, name, sex, _, region, *_ = line.split("\t")
        people[name] = ({"M": "male", "F": "female"}[sex], region.split(",")[0])
    fewest, most = config["syllables"]
    usable: dict[str, list[Any]] = defaultdict(list)
    for path in sorted(folder.glob("*.wav")):
        turns = []
        for line in path.with_suffix(".txt").read_text("utf-8-sig").splitlines():
            stretch, speaker, _, text = line.split("\t", 3)
            start, end = (float(one) for one in stretch.strip("[]").split(","))
            turns.append((start, end, speaker, text.strip()))
        for at, (start, end, speaker, text) in enumerate(turns):
            others = [one for number, one in enumerate(turns) if number != at]
            alone = all(one[0] > end + 0.2 or one[1] < start - 0.2 for one in others)
            only_words = not re.search(r"[^\u3400-\u9fff，。！？、；：,.!?\s]", text)
            # Every recording begins with a line that names the company and the date.
            announced = "爱数智慧" in text
            if speaker in people and alone and only_words and not announced:
                if fewest <= sum(map(is_chinese, text)) <= most and end - start < 20:
                    usable[speaker].append((path, start, end, text))
    draw = random.Random(CONFIG["seed"])
    order = sorted(usable)
    draw.shuffle(order)
    items: list[Item] = []
    dropped = 0
    for speaker in order:
        if len(items) >= config["phrases"]:
            break
        found = usable[speaker]
        for path, start, end, text in draw.sample(found, min(len(found), 2)):
            with wave.open(str(path), "rb") as file:
                assert (file.getframerate(), file.getnchannels()) == (RATE, 1)
                file.setpos(round(max(start - MARGIN, 0) * RATE))
                frames = file.readframes(round((end - start + 2 * MARGIN) * RATE))
            piece = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32_768
            if background(piece) < CONFIG["youtube"]["background_db"]:
                dropped += 1
                continue
            name = f"{path.stem}-{round(start * 1000)}"
            target = OUTPUT / "ramc-phrases" / f"{name}.wav"
            write_wave(target, piece)
            sex, region = people[speaker]
            items.append(
                {
                    "id": name,
                    "set": "ramc",
                    "text": text,
                    "speaker": speaker,
                    "voice": speaker,
                    "sex": sex,
                    "group": region,
                    "wav": str(target),
                }
            )
    print(f"RAMC: {len(items)} phrases, {len(usable)} speakers; loud background {dropped}")
    return items


# ---------- are the words right? --------------------------------------------------------------


def syllables(text: str) -> list[str] | None:
    """Without tones. None if there is something that nobody can read as Chinese."""
    if re.search(r"[A-Za-z0-9]", text):
        return None
    return [one.initial + one.final for one in read("".join(filter(is_chinese, text)))]


def check(items: list[Item], heard: dict[str, dict[str, str]], correct: bool) -> list[Item]:
    """Compares every text with both recognizers. ``correct`` says whether a text may change."""
    result = []
    for item in items:
        texts = [simplify(found[item["id"]]) for found in heard.values()]
        own, one, other = (syllables(text) for text in (item["text"], *texts))
        verdict = "unclear"
        if own is not None and one is not None and other is not None:
            verdict = measure.caption_verdict(own, one, other)
        changed: dict[str, Any] = {"caption": verdict}
        if verdict == "corrected" and correct:
            changed |= {"before": item["text"], "text": "".join(filter(is_chinese, texts[1]))}
        result.append(item | changed)
    return result


def readable(item: Item) -> bool:
    try:
        audio.load(item["wav"])
    except SpeechCoachError:
        return False
    return True
