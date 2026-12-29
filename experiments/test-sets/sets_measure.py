"""How good scores are at finding mistakes, with intervals drawn by speaker. No files here."""

import random
from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations, pairwise

import numpy as np

PARTS = ("initial", "final", "tone")
NO_ANSWER = -np.inf

Marks = Sequence[int]
"""Of the three teachers: 1 is right, 0 is wrong."""


# ---------- the teachers ----------------------------------------------------------------------


def clear(marks: Marks) -> bool | None:
    """Whether the sound is wrong, None if the teachers disagree."""
    return {0: True, len(marks): False}.get(sum(marks))


def without_teacher(marks: Marks, teacher: int) -> bool | None:
    """What the two others say, None if they disagree."""
    return clear([one for number, one in enumerate(marks) if number != teacher])


def one_teacher(marks: Sequence[Marks]) -> dict[str, float]:
    """Each teacher in turn against the two others, where these agree."""
    counts = {(wrong, called): 0 for wrong in (True, False) for called in (True, False)}
    for one in marks:
        for teacher in range(len(one)):
            if (others := without_teacher(one, teacher)) is not None:
                counts[others, one[teacher] == 0] += 1
    wrong, right = (counts[one, True] + counts[one, False] for one in (True, False))
    return {
        "false_alarms": counts[False, True] / right,
        "found": counts[True, True] / wrong,
        "right": right,
        "wrong": wrong,
    }


def agreement(marks: Sequence[Marks]) -> dict[str, float]:
    """Of two teachers: Cohen's kappa, the mean of all pairs, and how often a second one agrees."""
    table = np.array(marks)
    kappas, both, any_of_two = [], 0, 0
    for one, other in combinations(table.T, 2):
        same = np.mean(one == other)
        chance = one.mean() * other.mean() + (1 - one.mean()) * (1 - other.mean())
        kappas.append((same - chance) / (1 - chance))
        both += 2 * int(np.sum((one == 0) & (other == 0)))
        any_of_two += int(np.sum(one == 0) + np.sum(other == 0))
    return {"kappa": float(np.mean(kappas)), "second_agrees": both / any_of_two}


def halves(mistakes: Mapping[str, int], seed: int) -> tuple[list[str], list[str]]:
    """Speakers for development and for the test, with about as many mistakes in both."""
    order = sorted(mistakes, key=lambda one: (mistakes[one], one))
    draw = random.Random(seed)
    first, second = [], []
    for at in range(0, len(order), 2):
        pair = order[at : at + 2]
        draw.shuffle(pair)
        first += pair[:1]
        second += pair[1:]
    return sorted(first), sorted(second)


# ---------- scores ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Cases:
    """One row for each sound that is judged."""

    scores: np.ndarray
    """Higher when it is more likely wrong. ``NO_ANSWER`` is never called wrong."""
    wrong: np.ndarray
    speakers: np.ndarray
    """Numbers from 0. What an interval draws."""


def cases(
    scores: Sequence[float | None], wrong: Sequence[bool], speakers: Sequence[Hashable]
) -> Cases:
    numbers = {one: number for number, one in enumerate(dict.fromkeys(speakers))}
    return Cases(
        np.array([NO_ANSWER if one is None else one for one in scores], dtype=float),
        np.array(wrong, dtype=bool),
        np.array([numbers[one] for one in speakers], dtype=int),
    )


@dataclass(frozen=True)
class Measured:
    """One value for each row of weights."""

    found: np.ndarray
    false_alarms: np.ndarray
    threshold: np.ndarray
    area: np.ndarray


def measure(one: Cases, limit: float | np.ndarray, weights: np.ndarray | None = None) -> Measured:
    """The most mistakes found with at most ``limit`` false alarms, and the area under the curve.

    A threshold calls every score from there on wrong, so equal scores stay together. That is
    strict to a system that only says yes or no. ``limit`` may differ from row to row.
    """
    weights = np.ones((1, one.scores.size)) if weights is None else weights
    order = np.argsort(-one.scores, kind="stable")
    scores = one.scores[order]
    last_of_equals = np.append(scores[1:] != scores[:-1], True)
    limits = np.broadcast_to(np.asarray(limit, dtype=float), len(weights))[:, None]
    parts = []
    pieces = max(1, len(weights) // 200)
    for chunk, allowed_alarms in zip(
        np.array_split(weights, pieces), np.array_split(limits, pieces), strict=True
    ):
        counted = chunk[:, order]
        found, alarms = (
            np.cumsum(counted * mask, axis=1)[:, last_of_equals]
            for mask in (one.wrong[order], ~one.wrong[order])
        )
        with np.errstate(invalid="ignore"):  # a draw without any mistake has no answer
            found, alarms = found / found[:, -1:], alarms / alarms[:, -1:]
        start = np.zeros((len(chunk), 1))
        found, alarms = np.hstack([start, found]), np.hstack([start, alarms])
        area = np.sum(np.diff(alarms) * (found[:, 1:] + found[:, :-1]) / 2, axis=1)
        steps = np.append(np.inf, scores[last_of_equals])
        allowed = (alarms <= allowed_alarms + 1e-12) & (steps > NO_ANSWER)
        best = np.where(allowed, np.arange(steps.size), 0).max(axis=1)
        rows = np.arange(len(chunk))
        parts.append((found[rows, best], alarms[rows, best], steps[best], area))
    return Measured(*(np.concatenate(values) for values in zip(*parts, strict=True)))


def drawn(speakers: np.ndarray, seed: int, draws: int = 2000) -> np.ndarray:
    """Weights: how often each case is there when whole speakers are drawn with replacement."""
    size = int(speakers.max()) + 1
    chosen = np.random.default_rng(seed).integers(0, size, (draws, size))
    counts = np.stack([np.bincount(one, minlength=size) for one in chosen])
    return counts[:, speakers].astype(float)


def interval(values: np.ndarray) -> list[float]:
    """Of 95%."""
    return [round(float(one), 4) for one in np.nanpercentile(values, [2.5, 97.5])]


def share_interval(
    hits: Sequence[bool], speakers: Sequence[Hashable], seed: int, draws: int = 2000
) -> list[float]:
    """Of a share, such as the false alarms on native speech."""
    one = cases([0.0] * len(hits), hits, speakers)
    size = int(one.speakers.max()) + 1
    called = np.bincount(one.speakers, weights=one.wrong, minlength=size)
    all_of = np.bincount(one.speakers, minlength=size)
    chosen = np.random.default_rng(seed).integers(0, size, (draws, size))
    return interval(called[chosen].sum(axis=1) / all_of[chosen].sum(axis=1))


# ---------- what is looked at beside ----------------------------------------------------------


def leaps(semitones: np.ndarray, smallest: float = 9.0, largest: float = 15.0) -> int:
    """Leaps of about an octave between neighbouring voiced frames."""
    steps = np.abs(np.diff(semitones))
    return int(np.sum((steps >= smallest) & (steps <= largest)))


def caption_verdict(caption: Sequence[str], one: Sequence[str], other: Sequence[str]) -> str:
    """``kept``, ``corrected`` or ``unclear``, from syllables without tones.

    Recognizers leave out what a speaker repeats or mumbles. So both may be wrong in the same way
    when they only have less than the caption, and then nobody knows.
    """
    caption, one, other = list(caption), list(one), list(other)
    if one == other == caption:
        return "kept"
    if one != other or not one or _is_part_of(one, caption):
        return "unclear"
    return "corrected"


def _is_part_of(some: Sequence[str], whole: Sequence[str]) -> bool:
    """Whether ``some`` is ``whole`` with syllables left out."""
    rest = iter(whole)
    return all(one in rest for one in some)


def speed(times: Sequence[tuple[float, float]], pause: float = 0.15) -> float:
    """Syllables in a second of speech, without the pauses."""
    gaps = sum(
        after[0] - before[1] for before, after in pairwise(times) if after[0] - before[1] >= pause
    )
    return len(times) / (times[-1][1] - times[0][0] - gaps)


def by_group[Row](
    rows: Sequence[Row], group: Callable[[Row], Hashable]
) -> dict[Hashable, list[Row]]:
    result: dict[Hashable, list[Row]] = {}
    for row in rows:
        result.setdefault(group(row), []).append(row)
    return result
