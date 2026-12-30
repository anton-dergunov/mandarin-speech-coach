"""The rules by which slow recordings are chosen, on made-up answers and sounds."""

import numpy as np
from slow_task import STRETCHED, decide, listened_to, shape
from sounds import tone

RATE = 16_000
KORE = "gemini-kore"


def test_a_gap_inside_the_phrase_counts_and_silence_around_it_does_not():
    speech, silence = tone(0.5, rate=RATE), np.zeros(RATE // 2, np.float32)

    seconds, gaps = shape(np.concatenate([silence, speech, silence, speech, silence]), RATE)

    assert abs(seconds - 1.5) <= 0.03 and gaps == 1
    assert shape(np.concatenate([silence, speech, silence]), RATE)[1] == 0


def way(name, pace, gaps=0, doubted=0):
    return {"voice": KORE, "way": name, "pace": pace, "gaps": gaps, "doubted": doubted}


def test_what_is_hardly_slower_or_much_slower_or_often_doubted_is_not_listened_to():
    summary = [way("clear", 1.0), way("a", 1.1), way("b", 1.3, doubted=2), way("c", 1.6)]
    summary.append(way("d", 3.0))

    assert listened_to(summary, KORE) == ["c"]


def test_the_two_with_the_fewest_faults_are_listened_to():
    summary = [way("a", 1.33, gaps=2), way("b", 1.8), way("c", 1.4)]

    assert listened_to(summary, KORE) == ["c", "b"]


def screen(phrase, stretched, slow, repeat=False, apart=()):
    marks = {STRETCHED: stretched, "a": slow}
    about = {"voice": KORE, "phrase": phrase, "repeat": repeat}
    return {**about, "marks": marks, "wrong": [], "apart": list(apart)}


def test_a_lead_has_to_be_larger_than_the_own_difference():
    clear_lead = [screen("一", 3, 5), screen("二", 3, 4), screen("一", 3, 4, repeat=True)]
    small_lead = [screen("一", 3, 4), screen("二", 4, 4), screen("一", 5, 4, repeat=True)]

    assert decide(clear_lead, KORE)["wins"] == "a"
    assert decide(small_lead, KORE)["wins"] is None


def test_what_falls_into_single_words_more_often_does_not_win():
    answers = [
        screen("一", 3, 5, apart=["a"]),
        screen("二", 3, 5),
        screen("一", 3, 5, repeat=True),
    ]

    assert decide(answers, KORE)["wins"] is None
