from collections.abc import Sequence

import numpy as np
import pytest
from sounds import silence, voice

from mandarin_speech_coach import pitch

STEP = 0.016
SPEAKER = pitch.Voice(200.0, 100.0, 400.0)


def contour(*semitones: float, middle: float = 200.0, seconds: float = 0.4) -> np.ndarray:
    """Hertz at every sample, straight between the given heights."""
    size = round(seconds * 16_000)
    heights = np.interp(np.linspace(0, 1, size), np.linspace(0, 1, len(semitones)), semitones)
    return middle * 2 ** (heights / 12)


def curves_of(*syllables: np.ndarray, speaker: pitch.Voice | None = SPEAKER) -> list[pitch.Curve]:
    """Through the real extractor: 0.2 s of silence before each syllable and at the end."""
    parts = [part for one in syllables for part in (silence(0.2), voice(one))]
    track = pitch.extract(np.concatenate([*parts, silence(0.2)]))
    found = speaker or pitch.measure_voice([track])
    assert found is not None
    times = []
    end = 0.0
    for one in syllables:
        start = end + 0.2
        end = start + one.size / 16_000
        times.append((start, end))
    return pitch.curves(track.times, pitch.clean(track, found), times, [""] * len(times))


def track_of(hertz: Sequence[float], confidence: Sequence[float] | None = None) -> pitch.Track:
    values = np.array(hertz, dtype=float)
    sure = np.array(confidence) if confidence else (values > 0).astype(float)
    return pitch.Track(np.arange(values.size) * STEP, values, sure)


@pytest.mark.parametrize("heights", [(4, 4), (-3, 4), (5, -5), (-2, -6, 1)])
def test_a_tone_of_known_pitch_gives_its_curve(heights):
    (found,) = curves_of(contour(*heights))

    assert found.points is not None
    wanted = np.interp(np.linspace(0, 1, 20), np.linspace(0, 1, len(heights)), heights)
    # The first and last points fall into the soft edges of the sound.
    assert found.points[1:-1] == pytest.approx(wanted[1:-1], abs=0.7)


def test_the_same_phrase_in_a_higher_voice_gives_the_same_curves():
    tones = [(4, 4), (-3, 4), (5, -5)]
    low = curves_of(*(contour(*one, middle=130) for one in tones), speaker=None)
    high = curves_of(*(contour(*one, middle=130 * 2 ** (5 / 12)) for one in tones), speaker=None)

    for one, other in zip(low, high, strict=True):
        assert one.points == pytest.approx(other.points, abs=0.5)


def test_a_whisper_has_no_curve_but_a_reason():
    whisper = np.random.default_rng(1).normal(0, 0.05, 16_000).astype(np.float32)
    track = pitch.extract(whisper)

    assert pitch.measure_voice([track]) is None
    nothing = np.full(track.times.size, np.nan)
    (found,) = pitch.curves(track.times, nothing, [(0.2, 0.6)], ["sh"])
    assert (found.points, found.reason) == (None, "no voice")


def test_three_frames_are_too_little():
    semitones = pitch.clean(track_of([0] * 10 + [200] * 3 + [0] * 10), SPEAKER)

    found = pitch.curve(np.arange(23) * STEP, semitones, 0.0, 0.36)

    assert (found.points, found.reason) == (None, "too little voice")


def test_a_sliver_makes_its_neighbours_doubtful_too():
    track = track_of([200] * 100)
    times = [(0.0, 0.3), (0.3, 0.6), (0.6, 0.62), (0.62, 1.0), (1.0, 1.4)]

    found = pitch.curves(track.times, pitch.clean(track, SPEAKER), times, [""] * 5)

    assert [one.reason for one in found] == [
        None,
        "a neighbour was not found",
        "not found",
        "a neighbour was not found",
        None,
    ]


def test_a_jump_by_an_octave_is_dropped():
    # The prototype drew such dots near 75 Hz.
    hertz = [200.0] * 10 + [75.0] * 2 + [200.0] * 10
    speaker = pitch.measure_voice([track_of(hertz)])
    assert speaker is not None

    found = pitch.curve(np.arange(22) * STEP, pitch.clean(track_of(hertz), speaker), 0, 0.35)

    assert found.points == (0.0,) * 20


@pytest.mark.parametrize("wrong", [100.0, 380.0])
def test_a_scrap_an_octave_away_is_cut_off_the_edge(wrong):
    # A creaky beginning, inside the range of the speaker. The first use had it in 今.
    hertz = [wrong] * 3 + [200.0] * 12 + [wrong] * 4

    found = pitch.curve(np.arange(19) * STEP, pitch.clean(track_of(hertz), SPEAKER), 0, 1)

    assert found.points == (0.0,) * 20
    assert (found.start, found.end) == pytest.approx((3 * STEP, 14 * STEP))


def test_a_steep_fall_is_no_leap():
    hertz = 200 * 2 ** (np.linspace(9, -9, 12) / 12)

    found = pitch.curve(np.arange(12) * STEP, pitch.clean(track_of(list(hertz)), SPEAKER), 0, 1)

    assert found.points is not None and None not in found.points
    assert found.points[0] == pytest.approx(9, abs=0.1)
    assert found.points[-1] == pytest.approx(-9, abs=0.1)


def test_a_single_wrong_frame_is_smoothed_away():
    hertz = [200.0] * 10 + [390.0] + [200.0] * 10

    assert np.all(pitch.clean(track_of(hertz), SPEAKER) == 0)


def test_unsure_frames_do_not_count():
    track = track_of([200] * 10 + [300] * 10, [0.9] * 10 + [0.4] * 10)

    assert np.isnan(pitch.clean(track, SPEAKER)).tolist() == [False] * 10 + [True] * 10


def test_short_gaps_are_bridged_and_long_ones_stay():
    def points(gap: int) -> tuple[float | None, ...]:
        hertz = [200.0] * 12 + [0.0] * gap + [200.0] * 12
        semitones = pitch.clean(track_of(hertz), SPEAKER)
        found = pitch.curve(np.arange(len(hertz)) * STEP, semitones, 0, 1).points
        assert found is not None
        return found

    assert None not in points(3)  # 48 ms
    broken = points(8)
    assert None in broken
    assert broken[0] is not None and broken[-1] is not None


def test_the_final_begins_with_the_voice_after_a_voiceless_initial():
    # The syllable before, a hiss, and the vowel from frame 20.
    semitones = np.array([0.0] * 8 + [np.nan] * 12 + [3.0] * 20)
    times = np.arange(40) * STEP

    assert pitch.final_start(times, semitones, 0.14, 0.64, "sh") == pytest.approx(20 * STEP)


def test_the_final_begins_after_the_usual_length_of_a_voiced_initial():
    times = np.arange(40) * STEP
    voiced = np.zeros(40)

    assert pitch.final_start(times, voiced, 0.1, 0.6, "m") == pytest.approx(0.16)
    assert pitch.final_start(times, voiced, 0.1, 0.6, "") == 0.1
    assert pitch.final_start(times, voiced, 0.1, 0.6, "d") == pytest.approx(0.136)
    # Never more than half of a short syllable.
    assert pitch.final_start(times, voiced, 0.1, 0.18, "m") == pytest.approx(0.14)


def test_height_and_shape_are_apart():
    rising = [float(one) for one in range(20)]

    assert pitch.distance([one + 3 for one in rising], rising) == pitch.Distance(3.0, 0.0)
    found = pitch.distance(rising, rising[::-1])
    assert found is not None and found.height == 0 and found.shape > 5


def test_no_distance_without_enough_in_common():
    level: list[float | None] = [0.0] * 20

    assert pitch.distance(None, level) is None
    assert pitch.distance([0.0] * 9 + [None] * 11, level) is None
