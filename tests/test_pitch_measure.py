import numpy as np
import pitch_measure as measure


def row(tone: int, points: list[float], after: int | None = 1) -> dict:
    return {"id": "a", "tone": tone, "before": None, "after": after, "points": points}


RISING = [float(one) for one in np.linspace(-3, 4, 20)]
FALLING = RISING[::-1]
SHAPES = [[4.0] * 20, RISING, [-6.0] * 20, FALLING, [0.0] * 20]


def test_the_nearest_shape_is_named():
    table = measure.as_table(
        measure.average_shapes([row(n, one) for n, one in enumerate(SHAPES, 1)] * 3, needed=3)
    )
    rows = [row(2, [one + 1 for one in RISING]), row(4, FALLING), row(1, [-5.0] * 20)]

    assert measure.nearest(rows, table) == [2, 4, 3]
    assert measure.nearest(rows, table, "warped") == [2, 4, 3]
    assert measure.share(rows, [2, 4, 3]) == 2 / 3


def test_rare_neighbours_are_left_out_but_count_for_the_wider_shapes():
    rows = [row(1, [2.0] * 20, after=1)] * 3 + [row(1, [6.0] * 20, after=4)]

    found = measure.average_shapes(rows, needed=3)

    assert set(found) == {"-11", "*11", "-1*", "*1*"}
    assert found["*1*"]["points"] == [3.0] * 20
