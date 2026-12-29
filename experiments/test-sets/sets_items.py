"""Which recordings are in the test sets, and what is known about them.

An item is a dictionary: `id`, `set`, `text` in simplified characters, `wav`, `speaker` (what an
interval draws), `voice` (recordings that share a pitch range), and what a set knows beside.
"""

import json
import random
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
from typing import Any

from sets_measure import PARTS, clear, halves

from mandarin_speech_coach import acoustic
from mandarin_speech_coach.phrase import parse_phrase
from mandarin_speech_coach.pinyin import is_chinese

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
CONFIG = json.loads((HERE / "config.json").read_text("utf-8"))
OUTPUT = ROOT / "data" / "experiments" / "test-sets"
ALIGNMENT = ROOT / "data" / "experiments" / "alignment"
SPLIT = HERE / "split.json"

Item = dict[str, Any]

_TEACHERS_CALL_IT = {"initial": "phoneme_consonant", "final": "phoneme_vowel", "tone": "tone"}


@cache
def _converter() -> Any:
    from opencc import OpenCC

    return OpenCC(CONFIG["ompal"]["traditional_to_simplified"])


def simplify(text: str) -> str:
    """For texts that may be simplified already: there 么 would become 幺, which is another word."""
    found = _converter().convert(text)
    assert len(found) == len(text)
    return "".join(own if own == "么" else one for own, one in zip(text, found, strict=True))


# ---------- OMPAL -----------------------------------------------------------------------------


def ompal_marks() -> dict[str, Any]:
    """The marks of all three teachers for every sentence of a learner."""
    path = OUTPUT / "ompal" / "x" / "non-native_scores-detail.json"
    return {
        name: {
            "text": scores["text"],
            "entries": ["".join(word["text"]) for word in scores["words"]],
            "marks": {
                part: [[int(mark) for mark in word[called]] for word in scores["words"]]
                for part, called in _TEACHERS_CALL_IT.items()
            },
        }
        for name, scores in json.loads(path.read_text("utf-8")).items()
    }


def split_learners() -> dict[str, list[str]]:
    mistakes: Counter[str] = Counter()
    for name, one in ompal_marks().items():
        mistakes[name[:6]] += sum(clear(marks) is True for marks in one["marks"]["tone"])
    development, test = halves(mistakes, CONFIG["seed"])
    return {"development": development, "test": test}


def learners() -> list[Item]:
    half_of = {
        speaker: half
        for half, speakers in json.loads(SPLIT.read_text("utf-8")).items()
        for speaker in speakers
    }
    items = []
    for name, one in ompal_marks().items():
        text = simplify(one["text"])
        if len(parse_phrase(text)) != len(one["entries"]):
            print(f"{name}: the marks belong to another text, left out")
            continue
        if any(len(marks) != 3 for part in PARTS for marks in one["marks"][part]):
            print(f"{name}: a mark is missing, left out")
            continue
        items.append(
            {
                "id": name,
                "set": "learners",
                "half": half_of[name[:6]],
                "text": text,
                "speaker": name[:6],
                "voice": name[:6],
                "wav": str(OUTPUT / "ompal" / "x" / "wav" / f"SPEAKER{name[1:6]}" / f"{name}.wav"),
                "marks": one["marks"],
            }
        )
    return items


def ompal_natives() -> list[Item]:
    folder = OUTPUT / "ompal" / "x"
    items = []
    for name, scores in json.loads((folder / "native_scores.json").read_text("utf-8")).items():
        text = simplify(scores["text"])
        # In 00100217 and 00100218 the marks belong to another text or are shifted.
        odd = sum(len("".join(word["text"])) != 1 for word in scores["words"])
        if odd > 1 or len(parse_phrase(text)) != len(scores["words"]):
            print(f"{name}: the marks do not fit, left out")
            continue
        items.append(
            {
                "id": name,
                "set": "ompal natives",
                "text": text,
                "speaker": name[:6],
                "voice": name[:6],
                "wav": str(folder / "wav" / f"SPEAKER{name[1:6]}" / f"{name}.wav"),
            }
        )
    return items


# ---------- read speech -----------------------------------------------------------------------


def aishell() -> list[Item]:
    """Speakers who occur only in the test part, so that training loses nobody."""
    from concurrent.futures import ThreadPoolExecutor

    from huggingface_hub import hf_hub_download

    config = CONFIG["aishell3"]

    def fetch(name: str) -> str:
        return hf_hub_download(
            config["repository"],
            name,
            repo_type="dataset",
            revision=config["revision"],
            local_dir=OUTPUT / "aishell3",
        )

    def lines(name: str) -> list[str]:
        text = Path(fetch(name)).read_text("utf-8").splitlines()
        return [one for one in text if one.startswith("SSB")]

    people = {line.split("\t")[0]: line.split("\t")[2:4] for line in lines("spk-info.txt")}
    trained = {line[:7] for line in lines("train/label_train-set.txt")}
    vocabulary = frozenset(acoustic.vocabulary())
    usable: dict[str, list[Item]] = defaultdict(list)
    for line in lines("test/content.txt"):
        name, content = line.split("\t")
        name, speaker = name.removesuffix(".wav"), name[:7]
        parts = content.split()
        characters, sounds = parts[::2], parts[1::2]
        fits = len(characters) == len(sounds) and all(map(is_chinese, characters))
        if speaker in trained or not fits or not 4 <= len(characters) <= 25:
            continue
        if not vocabulary >= set(characters) or any(one[-1] not in "12345" for one in sounds):
            continue
        sex, accent = people[speaker]
        usable[speaker].append(
            {
                "id": name,
                "set": "aishell-3",
                "text": "".join(characters),
                "speaker": speaker,
                "voice": speaker,
                "sex": sex.strip(),
                "group": accent.strip(),
                "labelled": [int(one[-1]) for one in sounds],
                "wav": f"test/wav/{speaker}/{name}.wav",
            }
        )
    draw = random.Random(CONFIG["seed"])
    each = config["sentences_each"]
    items = []
    for sex, wanted in (("male", config["men"]), ("female", config["women"])):
        speakers = sorted(
            one for one, found in usable.items() if found[0]["sex"] == sex and len(found) >= each
        )
        print(f"AISHELL-3: {len(speakers)} speakers to choose from, {sex}")
        for speaker in sorted(draw.sample(speakers, min(wanted, len(speakers)))):
            found = sorted(usable[speaker], key=lambda one: one["id"])
            items += draw.sample(found, each)
    with ThreadPoolExecutor(16) as pool:
        for item, path in zip(items, pool.map(fetch, [one["wav"] for one in items]), strict=True):
            item["wav"] = path
    return items


def csmsc() -> list[Item]:
    return [
        {
            "id": one["id"],
            "set": "csmsc",
            "text": one["text"],
            "speaker": one["id"],  # one speaker only, so an interval draws sentences
            "voice": "csmsc",
            "sex": "female",
            "labelled": [int(label[-1]) for label in one["labels"]],
            "wav": str(ALIGNMENT / "recordings" / one["wav"]),
        }
        for one in json.loads((ALIGNMENT / "items.json").read_text("utf-8"))
        if one["set"] == "report"
    ]


def marks_table(items: list[Item], part: str) -> list[list[int]]:
    return [marks for item in items for marks in item["marks"][part]]
