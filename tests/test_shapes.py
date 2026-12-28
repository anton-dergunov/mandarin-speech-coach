from mandarin_speech_coach.shapes import Shape, expected, neighbours, pick


def shape(height: float) -> Shape:
    return Shape((height,) * 20, (1.0,) * 20)


def test_a_rare_combination_falls_back_to_a_wider_one():
    names = ("131", "*31", "13*", "*3*", "*51", "15*", "*5*")
    table = {name: shape(number) for number, name in enumerate(names)}

    def found(tone: int, before: int | None, after: int | None) -> str:
        return names[round(pick(table, tone, before, after).points[0])]

    assert found(3, 1, 1) == "131"
    assert found(3, 2, 1) == "*31"
    assert found(3, 1, 4) == "13*"
    assert found(3, None, None) == "*3*"
    # The height of a neutral tone comes from the tone before it.
    assert found(5, 1, 1) == "15*"


def test_neighbours_do_not_reach_across_a_break():
    assert neighbours([2, 3, 3, 3], [False, True, False, False]) == [
        (None, 3),
        (2, None),
        (None, 3),
        (3, None),
    ]


def test_native_speakers_make_the_known_shapes():
    first, second, third, fourth = (expected(tone, None, 1).points for tone in (1, 2, 3, 4))

    assert max(first) - min(first) < 2
    assert second[-1] - min(second) > 0.8
    assert min(third) < min(first) - 3
    assert fourth[0] - fourth[-1] > 2


def test_a_third_tone_sinks_lowest_before_a_break():
    assert min(expected(3, 1, None).points) < min(expected(3, 1, 1).points) - 0.5


def test_a_neutral_tone_is_higher_after_a_first_than_after_a_fourth():
    assert expected(5, 1, None).points[0] > expected(5, 4, None).points[0] + 0.5
