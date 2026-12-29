from reference_run import places, variation


def test_equal_marks_share_their_places():
    assert places({"a": 5, "b": 4, "c": 4, "d": 2}) == {"a": 1, "b": 2.5, "c": 2.5, "d": 4}
    assert places({"a": 3, "b": 3, "c": 3}) == {"a": 2, "b": 2, "c": 2}


def test_places_do_not_depend_on_how_strict_a_screen_was_marked():
    assert places({"a": 5, "b": 4, "c": 3}) == places({"a": 3, "b": 2, "c": 1})


def test_the_variation_compares_a_repeated_screen_with_its_own_first_answer():
    first = [
        {"group": "women", "phrase": 1, "values": {"a": 5, "b": 1}},
        {"group": "men", "phrase": 1, "values": {"c": 1, "d": 1}},
    ]
    again = [{"group": "women", "phrase": 1, "values": {"a": 4, "b": 3}}]

    assert variation(first, again) == 1.5
