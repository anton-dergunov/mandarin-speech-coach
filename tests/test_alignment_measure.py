"""The arithmetic of experiments/alignment: a wrong sign here would decide wrongly."""

import measure
import pytest


def labels(*intervals: tuple[float, float, str]) -> str:
    """A label file as CSMSC has it, with its header and its line ends."""
    body = [f'{start}\r\n{end}\r\n"{sound}"' for start, end, sound in intervals]
    header = ['File type = "ooTextFile"', "0", "2.66", "<exists>", "1", '"IntervalTier"']
    return "\r\n".join([*header, '"000001.interval"', "0", "2.66", str(len(body)), *body])


def test_labels_become_syllables():
    found = measure.read_labels(
        labels(
            (0, 0.3, "sil"),
            (0.3, 0.4, "k"),
            (0.4, 0.5, "a2"),
            (0.5, 0.6, "er2"),
            (0.6, 0.8, "sp1"),
            (0.8, 0.9, "zh"),
            (0.9, 1.1, "uang4"),
            (1.1, 1.3, "sil"),
        )
    )
    assert found == [
        measure.Syllable(0.3, 0.4, 0.5, "k", "a2"),
        measure.Syllable(0.5, 0.5, 0.6, "", "er2"),
        measure.Syllable(0.8, 0.9, 1.1, "zh", "uang4"),
    ]


@pytest.mark.parametrize("sound", ["ianr3", "enr5", "ar4"])
def test_an_r_coloured_syllable_is_refused(sound):
    assert measure.read_labels(labels((0, 0.1, "d"), (0.1, 0.3, sound))) is None


def test_a_border_that_is_late_has_a_positive_error():
    assert measure.border_errors([(0.35, 0.5)], [(0.3, 0.6)]) == [pytest.approx([0.05, -0.1])]


def test_borders_at_pauses_and_edges_are_told_apart():
    truth = [(0.1, 0.3), (0.3, 0.5), (0.7, 0.9)]
    assert measure.border_kinds(truth) == [
        ["edge", "inner"],
        ["inner", "pause"],
        ["pause", "edge"],
    ]


def test_the_summary_removes_the_offset():
    found = measure.summary([0.03, 0.08, 0.13], offset=0.03, within=0.05)
    assert found["within"] == pytest.approx(2 / 3, abs=1e-4)
    assert (found["median_ms"], found["signed_median_ms"]) == (50, 50)
    assert found["borders"] == 3


def test_the_interval_draws_sentences():
    same = {str(number): [0.0, 0.1] for number in range(20)}
    assert measure.share_interval(same, 0, 0.05, seed=1) == [0.5, 0.5]
