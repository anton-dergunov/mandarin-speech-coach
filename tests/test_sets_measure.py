import numpy as np
import pytest
from sets_measure import (
    NO_ANSWER,
    agreement,
    caption_verdict,
    cases,
    clear,
    drawn,
    halves,
    interval,
    leaps,
    measure,
    one_teacher,
    share_interval,
    speed,
)

RIGHT, WRONG = [False] * 100, [True] * 20
WHO = [number % 10 for number in range(120)]


def test_a_perfect_system_finds_everything():
    result = measure(cases([0.1] * 100 + [0.9] * 20, RIGHT + WRONG, WHO), 0.05)
    assert (result.found[0], result.false_alarms[0], result.area[0]) == (1, 0, 1)
    assert result.threshold[0] == 0.9


def test_a_random_system_finds_as_much_as_it_blames():
    noise = np.random.default_rng(1)
    wrong = [number % 4 == 0 for number in range(20_000)]
    result = measure(cases(list(noise.random(20_000)), wrong, wrong), 0.05)
    assert result.area[0] == pytest.approx(0.5, abs=0.02)
    assert result.found[0] == pytest.approx(0.05, abs=0.01)


def test_equal_scores_are_called_wrong_together_or_not_at_all():
    # Calls 10 of 100 right ones wrong, and 15 of 20 wrong ones.
    said = [1.0] * 10 + [0.0] * 90 + [1.0] * 15 + [0.0] * 5
    one = cases(said, RIGHT + WRONG, WHO)
    assert measure(one, 0.05).found[0] == 0
    assert measure(one, 0.10).found[0] == 0.75
    constant = measure(cases([3.0] * 120, RIGHT + WRONG, WHO), 0.05)
    assert (constant.found[0], constant.area[0]) == (0, 0.5)


def test_no_answer_is_never_called_wrong():
    result = measure(cases([0.0] * 100 + [None] * 10 + [1.0] * 10, RIGHT + WRONG, WHO), 1.0)
    assert result.found[0] == 0.5
    assert result.threshold[0] > NO_ANSWER


def test_the_threshold_gives_the_stated_result_again():
    noise = np.random.default_rng(2)
    scores = np.round(np.concatenate([noise.normal(0, 1, 100), noise.normal(1, 1, 20)]), 1)
    result = measure(cases(list(scores), RIGHT + WRONG, WHO), 0.05)
    called = scores >= result.threshold[0]
    assert called[:100].mean() == pytest.approx(result.false_alarms[0])
    assert called[100:].mean() == pytest.approx(result.found[0])


def test_an_interval_draws_speakers_and_not_syllables():
    # Two speakers, one always heard rightly and one never: 200 syllables say as much as two.
    hits, who = [True] * 100 + [False] * 100, ["a"] * 100 + ["b"] * 100
    assert share_interval(hits, who, 1) == [0, 1]
    assert share_interval(hits, list(range(200)), 1)[0] > 0.4


def test_weights_count_like_repeated_cases():
    noise = np.random.default_rng(3)
    scores, wrong = noise.random(60), noise.random(60) < 0.3
    who = np.arange(60) % 6
    one = cases(list(scores), list(wrong), list(who))
    weights = drawn(one.speakers, 5, 3)
    quick = measure(one, 0.2, weights)
    for number, weight in enumerate(weights.astype(int)):
        again = np.repeat(np.arange(60), weight)
        slow = measure(cases(list(scores[again]), list(wrong[again]), list(who[again])), 0.2)
        assert quick.found[number] == pytest.approx(slow.found[0])
        assert quick.area[number] == pytest.approx(slow.area[0])


def test_draws_without_a_mistake_are_left_out():
    assert interval(np.array([np.nan, 0.5, 0.5])) == [0.5, 0.5]


def test_teachers():
    assert [clear(one) for one in ([1, 1, 1], [0, 0, 0], [1, 0, 0])] == [False, True, None]
    marks = [[1, 1, 1]] * 8 + [[0, 0, 0]] * 2 + [[0, 1, 1]] * 3
    found = one_teacher(marks)
    # Right: 3 x 8, and 3 for the first teacher, who is alone there. Wrong: 3 x 2.
    assert (found["right"], found["wrong"]) == (27, 6)
    assert found["false_alarms"] == pytest.approx(3 / 27)
    assert found["found"] == 1
    assert agreement([[1, 1, 1], [0, 0, 0]]) == {"kappa": 1, "second_agrees": 1}


def test_every_speaker_is_in_one_half():
    mistakes = {f"{number:02}": number**2 for number in range(46)}
    first, second = halves(mistakes, 1)
    assert len(first) == len(second) == 23
    assert set(first) | set(second) == set(mistakes)
    of = [sum(mistakes[one] for one in half) for half in (first, second)]
    assert min(of) / max(of) > 0.9
    assert halves(mistakes, 1) == (first, second) != halves(mistakes, 2)


@pytest.mark.parametrize(
    ("one", "other", "expected"),
    [
        ("wo men zou", "wo men zou", "kept"),
        ("ta men zou", "ta men zou", "corrected"),
        ("wo men dou zou", "wo men dou zou", "corrected"),
        ("wo zou", "wo zou", "unclear"),  # both may have tidied up
        ("wo men zou", "ta men zou", "unclear"),
        ("", "", "unclear"),
    ],
)
def test_captions(one, other, expected):
    assert caption_verdict("wo men zou".split(), one.split(), other.split()) == expected


def test_leaps_of_an_octave():
    nan = np.nan
    assert leaps(np.array([0, 0.5, 12.4, 12.3, 0.2, nan, 12, 6, 0, 24.0])) == 2


def test_speed_leaves_out_pauses():
    assert speed([(0.0, 0.2), (0.2, 0.4), (1.4, 1.6), (1.65, 1.8)]) == pytest.approx(5)


def test_every_draw_may_have_its_own_limit():
    said = [1.0] * 10 + [0.0] * 90 + [1.0] * 15 + [0.0] * 5
    found = measure(cases(said, RIGHT + WRONG, WHO), np.array([0.05, 0.2]), np.ones((2, 120))).found
    assert found.tolist() == [0, 0.75]
