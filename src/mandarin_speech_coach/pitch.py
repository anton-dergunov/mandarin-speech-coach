"""The pitch of every syllable: a clean curve in semitones, or the reason why there is none."""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from typing import Any, Literal

import numpy as np

from mandarin_speech_coach.audio import SAMPLE_RATE

POINTS = 20
"""Every curve is stretched to this length, so that slow and fast syllables can be compared."""

SURE = 0.5
"""Frames with less confidence are treated as unvoiced. The extractor's own limit."""
LOWEST_HERTZ, HIGHEST_HERTZ = 50.0, 600.0
"""What a speaking voice can do. Within it, the range of each speaker is narrower."""
BELOW_QUARTILE, ABOVE_QUARTILE = 0.55, 1.5
"""A speaker's range: this much of the first and of the third quartile.

De Looze and Hirst take 0.75 for Praat, but that cuts off the lowest third tones of a short phrase.
Below a half, errors by an octave come in. Compared in experiments/pitch.
"""
LONGEST_BRIDGE = 0.05
"""Seconds without voice that are bridged inside a syllable."""
LEAP = 9.0
"""Semitones between two neighbouring frames that no voice can do. Then the extractor took a creaky
voice for one an octave lower or higher. One learner's syllable in 50 has it, see
experiments/test-sets.
"""
SHORTEST_VOICE = 0.06
"""Seconds of voice that a curve needs."""
SHORTEST_SYLLABLE = 0.06
"""Shorter ones, in seconds, were not found: hardly any real syllable is that short."""

USUAL_INITIAL_SECONDS = {
    "b": 0.042, "p": 0.100, "m": 0.060, "f": 0.071, "d": 0.036, "t": 0.102, "n": 0.056,
    "l": 0.045, "g": 0.047, "k": 0.104, "h": 0.085, "j": 0.069, "q": 0.108, "x": 0.092,
    "zh": 0.056, "ch": 0.105, "sh": 0.090, "r": 0.062, "z": 0.065, "c": 0.106, "s": 0.090,
}  # fmt: skip
"""Medians of one trained speaker, see "Where the final begins" in experiments/alignment."""
_VOICED_INITIALS = frozenset("mnlr")
_EARLY = 0.05
"""How much too late our start of a syllable may be, in seconds."""

Reason = Literal["not found", "a neighbour was not found", "no voice", "too little voice"]


@dataclass(frozen=True)
class Track:
    """What an extractor says about a whole recording, one value per frame."""

    times: np.ndarray
    hertz: np.ndarray
    confidence: np.ndarray


@dataclass(frozen=True)
class Voice:
    """A speaker's voice in Hertz."""

    median: float
    lowest: float
    highest: float


@dataclass(frozen=True)
class Curve:
    """The pitch in the final of a syllable, the part that carries the tone."""

    start: float
    end: float
    """Of its voiced part, or of the place where it was looked for."""
    points: tuple[float | None, ...] | None
    """Semitones above the speaker's median, evenly spread. None where the voice breaks off."""
    reason: Reason | None = None
    """Why there are no points."""


@dataclass(frozen=True)
class Distance:
    """Between two curves, in semitones."""

    height: float
    """How much higher the first one is, on average."""
    shape: float
    """How far apart they are once both have the same height."""

    @property
    def total(self) -> float:
        return float(np.hypot(self.height, self.shape))


def extract(samples: np.ndarray) -> Track:
    # The model does not adapt to the level, and quiet recordings are common.
    peak = float(np.abs(samples).max(initial=0.0))
    found = _extractor().detect(samples * (0.5 / peak) if peak else samples, SAMPLE_RATE)
    return Track(found.timestamps, found.pitch_hz, found.confidence)


@cache
def _extractor() -> Any:
    from swift_f0 import SwiftF0

    return SwiftF0(spin=False)


def measure_voice(tracks: Sequence[Track]) -> Voice | None:
    """From all recordings of one speaker, the more the better. None if nothing is voiced."""
    voiced = [one.hertz[_sure(one, LOWEST_HERTZ, HIGHEST_HERTZ)] for one in tracks]
    hertz = np.concatenate(voiced) if voiced else np.empty(0)
    if not hertz.size:
        return None
    first, third = np.percentile(hertz, [25, 75])
    lowest = max(float(first) * BELOW_QUARTILE, LOWEST_HERTZ)
    highest = min(float(third) * ABOVE_QUARTILE, HIGHEST_HERTZ)
    inside = hertz[(hertz >= lowest) & (hertz <= highest)]
    return Voice(float(np.median(inside)), lowest, highest)


def clean(track: Track, voice: Voice) -> np.ndarray:
    """Semitones above the speaker's median, NaN where there is no voice to trust."""
    sure = _sure(track, voice.lowest, voice.highest)
    semitones = np.full(track.hertz.size, np.nan)
    semitones[sure] = 12 * np.log2(track.hertz[sure] / voice.median)
    # A median over 3 frames, at the ends of a voiced stretch over the 2 that are there.
    padded = np.pad(semitones, 1, constant_values=np.nan)
    around = np.stack([padded[:-2], padded[1:-1], padded[2:]])
    inner = ~np.isnan(around).any(axis=0)
    semitones[inner] = np.median(around[:, inner], axis=0)
    return semitones


def curves(
    times: np.ndarray,
    semitones: np.ndarray,
    syllables: Sequence[tuple[float, float]],
    initials: Sequence[str],
) -> list[Curve]:
    """One for each syllable, given its start and end and its initial."""
    lost = [end - start < SHORTEST_SYLLABLE for start, end in syllables]
    result = []
    for number, ((start, end), initial) in enumerate(zip(syllables, initials, strict=True)):
        if lost[number]:
            result.append(Curve(start, end, None, "not found"))
        elif any(lost[max(number - 1, 0) : number + 2]):
            result.append(Curve(start, end, None, "a neighbour was not found"))
        else:
            final = final_start(times, semitones, start, end, initial)
            result.append(curve(times, semitones, final, end))
    return result


def final_start(
    times: np.ndarray, semitones: np.ndarray, start: float, end: float, initial: str
) -> float:
    """Where the voice begins after a voiceless initial, else after the initial's usual length."""
    if not initial:
        return start
    latest = start + (end - start) / 2
    usual = min(start + USUAL_INITIAL_SECONDS[initial], latest)
    if initial in _VOICED_INITIALS:
        return usual
    near = np.flatnonzero((times >= start - _EARLY) & (times <= latest))
    silent = near[np.isnan(semitones[near])]
    if not silent.size:
        return usual  # b, d and g are often voiced between vowels
    onset = silent[-1] + 1
    return float(times[onset]) if onset < times.size and times[onset] <= latest else usual


def curve(times: np.ndarray, semitones: np.ndarray, start: float, end: float) -> Curve:
    """The voiced part between two moments, stretched to 20 points."""
    voiced = np.flatnonzero((times >= start) & (times <= end) & ~np.isnan(semitones))
    if not voiced.size:
        return Curve(start, end, None, "no voice")
    step = float(times[1] - times[0])
    voiced = _longest_without_leap(voiced, semitones, round(LONGEST_BRIDGE / step))
    if voiced.size * step < SHORTEST_VOICE:
        return Curve(start, end, None, "too little voice")
    known = times[voiced]
    wanted = np.linspace(known[0], known[-1], POINTS)
    points = np.interp(wanted, known, semitones[voiced])
    after = np.clip(np.searchsorted(known, wanted), 1, known.size - 1)
    broken = known[after] - known[after - 1] - step >= LONGEST_BRIDGE
    on_frame = np.isclose(wanted, known[after]) | np.isclose(wanted, known[after - 1])
    return Curve(
        float(known[0]),
        float(known[-1]),
        tuple(
            None if gap else round(float(one), 2)
            for one, gap in zip(points, broken & ~on_frame, strict=True)
        ),
    )


def _longest_without_leap(voiced: np.ndarray, semitones: np.ndarray, bridge: int) -> np.ndarray:
    """Mostly a scrap of two frames goes, at an edge. Beyond a long gap the voice may be anywhere."""
    leaps = (np.abs(np.diff(semitones[voiced])) >= LEAP) & (np.diff(voiced) <= bridge)
    return max(np.split(voiced, np.flatnonzero(leaps) + 1), key=len)


def distance(
    one: Sequence[float | None] | None, other: Sequence[float | None] | None
) -> Distance | None:
    """None if either is missing, or if less than half of the points can be compared."""
    if one is None or other is None:
        return None
    pairs = [(a, b) for a, b in zip(one, other, strict=True) if a is not None and b is not None]
    if len(pairs) < POINTS / 2:
        return None
    apart = np.array([a - b for a, b in pairs])
    height = apart.mean()
    return Distance(
        round(float(height), 2), round(float(np.sqrt(np.mean((apart - height) ** 2))), 2)
    )


def _sure(track: Track, lowest: float, highest: float) -> np.ndarray:
    return (track.confidence >= SURE) & (track.hertz >= lowest) & (track.hertz <= highest)
