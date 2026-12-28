import pytest
from sounds import spoken

from mandarin_speech_coach.alignment import align, best_path, widen
from mandarin_speech_coach.errors import AlignmentError


# In all of these the prototype's aligner was wrong.
@pytest.mark.parametrize(
    ("frames", "phrase", "times"),
    [
        ([0, 0, 1, 1, 1, 0, 0, 2, 2, 2, 0, 3, 3, 3, 0], [1, 2, 3], [(2, 5), (7, 10), (11, 14)]),
        ([1, 1, 1, 2, 2, 2, 3, 3, 3], [1, 2, 3], [(0, 3), (3, 6), (6, 9)]),
        ([0, 1, 1, 0, 1, 1, 0], [1, 1], [(1, 3), (4, 6)]),
        ([0, 0, 1, 0, 0, 2], [1, 2], [(2, 3), (5, 6)]),
        ([1, 2], [1, 2], [(0, 1), (1, 2)]),
    ],
    ids=["pauses", "no pauses", "the same twice", "ends on a character", "one frame each"],
)
def test_known_times_are_found(frames, phrase, times):
    spikes = align(spoken(frames, tokens=5), phrase, blank=0)

    assert [(one.start, one.end) for one in spikes] == times
    assert [one.confidence for one in spikes] == pytest.approx([0.9] * len(phrase))


def test_a_character_that_was_not_said_gets_a_low_confidence():
    said, not_said = align(spoken([0, 1, 1, 0, 2, 2, 0], tokens=5), [1, 3], blank=0)

    assert said.confidence > 0.8
    assert not_said.confidence < 0.1


@pytest.mark.parametrize(("frames", "phrase"), [([1, 2], [1, 2, 3]), ([1, 1], [1, 1])])
def test_more_characters_than_frames_is_a_clear_error(frames, phrase):
    with pytest.raises(AlignmentError, match=f"too short for a phrase of {len(phrase)} syllables"):
        align(spoken(frames, tokens=5), phrase, blank=0)


def times(*expected: tuple[float, float]) -> list:
    return [pytest.approx(one) for one in expected]


def test_most_of_a_gap_belongs_to_the_character_before_it():
    spikes = [(0.2, 0.22), (0.5, 0.54), (0.7, 0.72)]
    assert widen(spikes, [], 0.9) == times((0, 0.444), (0.444, 0.668), (0.668, 0.9))


def test_a_pause_stays_a_pause():
    spikes = [(0.2, 0.22), (0.9, 0.92)]
    assert widen(spikes, [(0.4, 0.8)], 1.0) == times((0, 0.4), (0.8, 1.0))


def test_a_noise_within_a_pause_belongs_to_nobody():
    spikes = [(0.2, 0.22), (0.9, 0.92)]
    assert widen(spikes, [(0.3, 0.5), (0.6, 0.8)], 1.0) == times((0, 0.3), (0.8, 1.0))


def test_the_ends_stop_where_the_sound_does():
    assert widen([(0.3, 0.32)], [(0, 0.1), (0.5, 0.6)], 0.6) == times((0.1, 0.5))


def test_a_spike_inside_a_silence_never_shrinks():
    spikes = [(0.2, 0.3), (0.7, 0.72)]
    assert widen(spikes, [(0.25, 0.6)], 0.8) == times((0, 0.3), (0.6, 0.8))


def test_without_any_silence_a_character_does_not_grow_without_end():
    assert widen([(1.0, 1.1), (3.0, 3.1)], [], 5.0) == times((0.5, 1.6), (2.62, 3.6))


def test_the_border_and_the_growth_can_be_chosen():
    spikes = [(0.2, 0.22), (0.5, 0.54), (2.0, 2.02)]
    assert widen(spikes, [], 2.5, border_share=0.5, growth=0.3) == times(
        (0, 0.36), (0.36, 0.84), (1.7, 2.32)
    )


def test_the_best_path_merges_frames_but_not_syllables():
    assert best_path(spoken([0, 1, 1, 0, 1, 2, 2, 0], tokens=5), blank=0) == [1, 1, 2]
    assert best_path(spoken([0, 0, 0], tokens=5), blank=0) == []
