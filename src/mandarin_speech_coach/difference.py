"""What was heard against what was expected, syllable by syllable."""

from collections.abc import Sequence
from dataclasses import dataclass, fields
from typing import Literal

from mandarin_speech_coach.tones import SpokenSyllable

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
    target: Sequence[SpokenSyllable], heard: Sequence[SpokenSyllable]
) -> tuple[list[Pair], list[SpokenSyllable]]:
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
                    same = {one.name: getattr(expected, one.name) for one in fields(SpokenSyllable)}
                    readings[column] = SpokenSyllable(**same)
                continue
        if row and costs[row][column] == costs[row - 1][column] + _GAP:
            row -= 1
            pairs.append(Pair(row, None))
        else:
            column -= 1
            pairs.append(Pair(None, column))
    return pairs[::-1], readings


def wrong_parts(expected: SpokenSyllable, actual: SpokenSyllable) -> tuple[Part, ...]:
    """Tones are compared as spoken: 泥 heard for the 你 of 你好 is no mistake."""
    if expected.character == actual.character:
        return ()
    wrong: list[Part] = []
    if expected.initial != actual.initial:
        wrong.append("initial")
    if expected.final != actual.final:
        wrong.append("final")
    if not set(expected.spoken) & set(actual.spoken):
        wrong.append("tone")
    return tuple(wrong)
