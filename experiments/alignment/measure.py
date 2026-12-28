"""Reading hand-checked times, and errors against them. No models and no files here."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

_INTERVAL = re.compile(r'([\d.]+)\s+([\d.]+)\s+"([^"]*)"')
_SILENCE = frozenset({"sil", "sp", "sp1", "pl", ""})
_R_COLOURED = re.compile(r"(?!er\d).*r\d")
_BORDERS = ("start", "end")


@dataclass(frozen=True)
class Syllable:
    start: float
    final: float
    """Where the final begins; equal to ``start`` without an initial."""
    end: float
    initial: str
    label: str
    """The final with its tone, as in the label file: ``uan1``."""


def read_labels(text: str) -> list[Syllable] | None:
    """The syllables of a CSMSC label file: an initial, if any, and a final with a tone.

    ``None`` if one is r-coloured, because that is one syllable but two characters.
    """
    syllables = []
    initial: tuple[float, str] | None = None
    for start, end, sound in _INTERVAL.findall(text.partition('"IntervalTier"')[2]):
        if sound in _SILENCE:
            continue
        if _R_COLOURED.fullmatch(sound):
            return None
        if sound[-1].isdigit():
            begin, name = initial or (float(start), "")
            syllables.append(Syllable(begin, float(start), float(end), name, sound))
            initial = None
        else:
            initial = (float(start), sound)
    return syllables


def border_errors(
    found: Sequence[Sequence[float]], truth: Sequence[Sequence[float]]
) -> list[list[float]]:
    """How much later than the truth each syllable starts and ends, in seconds."""
    return [
        [start - true_start, end - true_end]
        for (start, end), (true_start, true_end) in zip(found, truth, strict=True)
    ]


def border_kinds(truth: Sequence[Sequence[float]]) -> list[list[str]]:
    """For every start and end: ``inner``, at a ``pause``, or at the ``edge`` of the phrase."""
    kinds = [["inner", "inner"] for _ in truth]
    for number in range(1, len(truth)):
        if truth[number][0] - truth[number - 1][1] > 1e-6:
            kinds[number - 1][1] = kinds[number][0] = "pause"
    kinds[0][0] = kinds[-1][1] = "edge"
    return kinds


def summary(errors: Sequence[float], offset: float = 0.0, within: float = 0.05) -> dict[str, float]:
    if not len(errors):
        return {"borders": 0}
    signed = np.asarray(errors) - offset
    size = np.abs(signed)
    return {
        "borders": int(signed.size),
        "within": round(float((size <= within).mean()), 4),
        "median_ms": round(float(np.median(size)) * 1000, 1),
        "p95_ms": round(float(np.percentile(size, 95)) * 1000, 1),
        "signed_median_ms": round(float(np.median(signed)) * 1000, 1),
    }


def share_interval(
    by_sentence: Mapping[str, Sequence[float]], offset: float, within: float, seed: int
) -> list[float]:
    """95% interval of the share within the limit. Sentences are drawn, since borders in one
    sentence are not independent."""
    good = np.array([np.sum(np.abs(np.array(e) - offset) <= within) for e in by_sentence.values()])
    size = np.array([len(e) for e in by_sentence.values()])
    drawn = np.random.default_rng(seed).integers(0, size.size, (2000, size.size))
    shares = good[drawn].sum(axis=1) / size[drawn].sum(axis=1)
    return [round(float(one), 4) for one in np.percentile(shares, [2.5, 97.5])]
