"""What was heard against what was expected, syllable by syllable."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Literal

from mandarin_speech_coach.pinyin import Syllable

Part = Literal["initial", "final", "tone"]

_GAP = 3  # as much as a syllable that is wrong in all three parts


@dataclass(frozen=True)
class Pair:
    """A target syllable and the heard one in its place, as positions in their lists."""

    target: int | None
    """None: this syllable was added."""
    heard: int | None
    """None: the target syllable is missing."""
    wrong: tuple[Part, ...] = ()


def compare(
    target: Sequence[Syllable], heard: Sequence[Syllable]
) -> tuple[list[Pair], list[Syllable]]:
    """Line both up with the fewest differences.

    Also returns the heard syllables again. Where the same character was heard as expected, it
    takes the expected reading: the dictionary may read 行 as háng in one and xíng in the other.
    """
    costs = [[_GAP * column for column in range(len(heard) + 1)]]
    for row, expected in enumerate(target, 1):
        costs.append([_GAP * row])
        for column, actual in enumerate(heard, 1):
            costs[row].append(
                min(
                    costs[row - 1][column - 1] + len(wrong_parts(expected, actual)),
                    costs[row - 1][column] + _GAP,
                    costs[row][column - 1] + _GAP,
                )
            )

    pairs: list[Pair] = []
    readings = list(heard)
    row, column = len(target), len(heard)
    while row or column:
        if row and column:
            expected, actual = target[row - 1], heard[column - 1]
            wrong = wrong_parts(expected, actual)
            if costs[row][column] == costs[row - 1][column - 1] + len(wrong):
                row, column = row - 1, column - 1
                pairs.append(Pair(row, column, wrong))
                if expected.character == actual.character:
                    readings[column] = replace(
                        actual,
                        pinyin=expected.pinyin,
                        initial=expected.initial,
                        final=expected.final,
                        tone=expected.tone,
                    )
                continue
        if row and costs[row][column] == costs[row - 1][column] + _GAP:
            row -= 1
            pairs.append(Pair(row, None))
        else:
            column -= 1
            pairs.append(Pair(None, column))
    return pairs[::-1], readings


def wrong_parts(expected: Syllable, actual: Syllable) -> tuple[Part, ...]:
    if expected.character == actual.character:
        return ()
    parts: tuple[Part, ...] = ("initial", "final", "tone")
    return tuple(one for one in parts if getattr(expected, one) != getattr(actual, one))
