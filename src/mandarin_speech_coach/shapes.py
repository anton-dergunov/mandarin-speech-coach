"""The pitch curve that a tone usually has between its neighbours.

Averages of native speech, made by ``experiments/pitch`` from AISHELL-3.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from mandarin_speech_coach.pinyin import NEUTRAL_TONE

ANY = "*"
NOTHING = "-"
"""A break or the end of the phrase in place of a neighbour."""


@dataclass(frozen=True)
class Shape:
    points: tuple[float, ...]
    """Semitones above the speaker's median."""
    spread: tuple[float, ...]
    """How much native speakers differ there, as a standard deviation."""


def expected(tone: int, before: int | None, after: int | None) -> Shape:
    """``before`` and ``after`` are the tones of the neighbours, None at a break."""
    return pick(shapes(), tone, before, after)


def pick(table: Mapping[str, Shape], tone: int, before: int | None, after: int | None) -> Shape:
    """The shape for exactly these neighbours, if it was heard often enough, else a wider one.

    What follows matters most, since only before a break a third tone rises again. A neutral tone
    is different: the tone before it decides its height.
    """
    left, right = (NOTHING if one is None else str(one) for one in (before, after))
    one_side = [(ANY, right), (left, ANY)]
    if tone == NEUTRAL_TONE:
        one_side.reverse()
    for sides in ((left, right), *one_side):
        if (found := table.get(key(tone, *sides))) is not None:
            return found
    return table[key(tone, ANY, ANY)]


def key(tone: int, before: str, after: str) -> str:
    """``-3*``: a third tone at the beginning, whatever follows."""
    return f"{before}{tone}{after}"


def neighbours(
    tones: Sequence[int], break_after: Sequence[bool]
) -> list[tuple[int | None, int | None]]:
    """For every syllable the tone before and the tone after it. None reaches across a break."""
    last = len(tones) - 1
    return [
        (
            None if number == 0 or break_after[number - 1] else tones[number - 1],
            None if number == last or break_after[number] else tones[number + 1],
        )
        for number in range(len(tones))
    ]


@cache
def shapes() -> dict[str, Shape]:
    text = (files("mandarin_speech_coach") / "data" / "shapes.json").read_text("utf-8")
    return {
        name: Shape(tuple(one["points"]), tuple(one["spread"]))
        for name, one in json.loads(text)["shapes"].items()
    }
