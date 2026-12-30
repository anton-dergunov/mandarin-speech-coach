"""The phrases to practise, and what each of them practises."""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from itertools import pairwise

from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase


@dataclass(frozen=True)
class Phrase:
    text: str
    meaning: str
    """In English, short."""
    group: str
    """The heading above it in ``data/phrases.txt``."""


@dataclass(frozen=True)
class Practice:
    """Computed, never written by hand, so that a phrase can be found by any of it."""

    initials: frozenset[str]
    finals: frozenset[str]
    syllables: frozenset[str]
    """Without tone: ``xi``."""
    tones: frozenset[int]
    """As they are usually spoken."""
    tone_pairs: frozenset[tuple[int, int]]
    """Of neighbours without a break between them."""
    length: int


@cache
def collection() -> tuple[Phrase, ...]:
    """In the order of the file, the most useful first."""
    found, group = [], ""
    text = (files("mandarin_speech_coach") / "data" / "phrases.txt").read_text("utf-8")
    for line in text.splitlines():
        if line.startswith("## "):
            group = line[3:]
        elif line and not line.startswith("#"):
            phrase, meaning = line.split("\t")
            found.append(Phrase(phrase, meaning, group))
    return tuple(found)


def practises(phrase: str) -> Practice:
    syllables: Sequence[PhraseSyllable] = parse_phrase(phrase)
    return Practice(
        initials=frozenset(one.initial for one in syllables if one.initial),
        finals=frozenset(one.final for one in syllables),
        syllables=frozenset(one.pinyin[:-1] for one in syllables),
        tones=frozenset(one.spoken[0] for one in syllables),
        tone_pairs=frozenset(
            (one.spoken[0], following.spoken[0])
            for one, following in pairwise(syllables)
            if not one.break_after
        ),
        length=len(syllables),
    )
