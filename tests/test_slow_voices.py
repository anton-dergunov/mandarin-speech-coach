"""The averages of the listening to new voices, on made-up answers."""

from women import averages


def screen(phrase, kore, leda, repeat=False, part="women, slow"):
    marks = {"kore": kore, "leda": leda}
    return {"part": part, "phrase": phrase, "repeat": repeat, "marks": marks}


def test_repeated_screens_show_how_steady_the_marks_are_and_do_not_count_twice():
    answers = [screen("一", 5, 3), screen("二", 4, 3), screen("一", 3, 3, repeat=True)]

    assert averages(answers) == {"women, slow": {"kore": 4.5, "leda": 3}, "varies": {"all": 1}}


def test_slow_and_clear_are_kept_apart_and_unfinished_screens_count_as_far_as_they_go():
    answers = [screen("一", 5, 3), screen("一", 2, 4, part="women, clear")]
    answers.append({**screen("二", 0, 0, repeat=True), "marks": {"kore": 1}})

    assert averages(answers) == {
        "women, slow": {"kore": 5, "leda": 3},
        "women, clear": {"kore": 2, "leda": 4},
    }
