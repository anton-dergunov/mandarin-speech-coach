"""What a tone classifier gets to see of every syllable. The same in training and in the app."""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from mandarin_speech_coach import pitch
from mandarin_speech_coach.audio import SAMPLE_RATE, Recording, Stretch

_QUIETEST = 1e-4
"""Of full scale. Digital silence would be infinitely quiet."""


@dataclass(frozen=True)
class Features:
    """One row for each syllable of a phrase."""

    curves: np.ndarray
    """20 points of the pitch in semitones above the speaker's median. NaN where the voice breaks
    off, and everywhere if there is no curve."""
    voiced: np.ndarray
    """The share of the final in which there is a voice to trust, 0 to 1. Creaky voices lose it."""
    loudness: np.ndarray
    """Decibels above the middle syllable of the phrase."""
    seconds: np.ndarray
    """The length of the whole syllable."""


def measure(
    sound: Recording,
    track: pitch.Track,
    voice: pitch.Voice | None,
    syllables: Sequence[Stretch],
    initials: Sequence[str],
) -> Features:
    """``track`` and ``syllables`` have the times of the original recording, not of the trimmed.

    ``voice`` is None if nothing in the recordings of this speaker is voiced.
    """
    semitones = np.full(track.times.size, np.nan) if voice is None else pitch.clean(track, voice)
    points = [one.points for one in pitch.curves(track.times, semitones, syllables, initials)]
    loudness = np.array([_decibels(sound, start, end) for start, end in syllables])
    return Features(
        np.array(
            [[np.nan if p is None else p for p in one or (None,) * pitch.POINTS] for one in points],
            dtype=np.float32,
        ).reshape(-1, pitch.POINTS),
        np.array(
            [
                _voiced(track.times, semitones, start, end, initial)
                for (start, end), initial in zip(syllables, initials, strict=True)
            ],
            dtype=np.float32,
        ),
        (loudness - np.median(loudness) if loudness.size else loudness).astype(np.float32),
        np.array([end - start for start, end in syllables], dtype=np.float32),
    )


def _voiced(
    times: np.ndarray, semitones: np.ndarray, start: float, end: float, initial: str
) -> float:
    final = pitch.final_start(times, semitones, start, end, initial)
    here = semitones[(times >= final) & (times <= end)]
    return float(np.mean(~np.isnan(here))) if here.size else 0.0


def _decibels(sound: Recording, start: float, end: float) -> float:
    first, last = (round((one - sound.offset) * SAMPLE_RATE) for one in (start, end))
    here = sound.samples[max(first, 0) : max(last, 0)]
    power = float(np.mean(here**2)) if here.size else 0.0
    return float(10 * np.log10(max(power, _QUIETEST**2)))
