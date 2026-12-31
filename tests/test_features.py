import numpy as np
import pytest
from sounds import silence, voice

from mandarin_speech_coach import audio, features, pitch

GAP = 0.2


def phrase(*syllables: np.ndarray, before: float = GAP) -> tuple[audio.Recording, list]:
    """Syllables with silence around them, as a trimmed recording, and their times."""
    parts, times, at = [silence(before)], [], before
    for one in syllables:
        times.append((at, at + one.size / 16_000))
        parts += [one, silence(GAP)]
        at = times[-1][1] + GAP
    return audio.trim(np.concatenate(parts)), times


def level(hertz: float = 200.0, seconds: float = 0.4, level: float = 0.3) -> np.ndarray:
    return voice(np.full(round(seconds * 16_000), hertz), level)


def measured(sound: audio.Recording, times: list, initials: list[str] | None = None):
    found = pitch.extract(sound.samples)
    track = pitch.Track(found.times + sound.offset, found.hertz, found.confidence)
    speaker = pitch.measure_voice([track])
    return features.measure(sound, track, speaker, times, initials or [""] * len(times))


def test_pitch_length_and_loudness_of_known_sounds():
    higher = 200 * 2 ** (3 / 12)
    # The level is that of the peak, and the same waveform at another height has the same shape.
    found = measured(*phrase(level(), level(seconds=0.2, level=0.15), level(higher)))

    assert found.curves.shape == (3, 20)
    assert np.nanmedian(found.curves[2]) - np.nanmedian(found.curves[0]) == pytest.approx(
        3, abs=0.3
    )
    assert found.seconds == pytest.approx([0.4, 0.2, 0.4], abs=1e-3)
    assert found.loudness[1] - found.loudness[0] == pytest.approx(-6, abs=0.7)
    assert np.median(found.loudness) == 0
    assert (found.voiced > 0.85).all()


def test_a_syllable_without_voice_keeps_its_row():
    noise = np.random.default_rng(1).normal(0, 0.05, 4_800).astype(np.float32)
    found = measured(*phrase(level(), noise, level()))

    assert np.isnan(found.curves[1]).all()
    assert found.voiced[1] < 0.2
    assert not np.isnan(found.curves[[0, 2]]).any()
    assert np.isfinite(found.loudness).all()


def test_silence_that_was_trimmed_does_not_move_the_loudness():
    quiet = level(level=0.03)
    near, far = (measured(*phrase(level(), quiet, level(), before=one)) for one in (0.05, 1.5))

    assert far.loudness == pytest.approx(near.loudness, abs=0.3)
    assert far.loudness[1] == pytest.approx(-20, abs=1)


def test_nobody_speaks():
    sound, times = phrase(level(), level())
    silent = pitch.Track(np.arange(50) * 0.016, np.zeros(50), np.zeros(50))
    found = features.measure(sound, silent, None, times, ["", ""])

    assert np.isnan(found.curves).all()
    assert (found.voiced == 0).all()
