import numpy as np
import pytest
from sets_items import simplify
from sets_speech import background, cut, place, syllables
from sounds import silence, tone

TEXT = "你好吗 我很好 谢谢"
WORDS = [
    ("你好", 0.2, 0.6),
    ("吗", 0.6, 0.8),
    ("我", 1.2, 1.4),
    ("很好", 1.4, 1.8),
    ("谢谢", 1.9, 2.3),
]


def test_words_are_found_in_the_text():
    units = place("好，好！", [("好", 0, 1), ("好", 1, 2)])
    assert [one[:2] for one in units] == [(0, 1), (2, 3)]


def test_phrases_are_cut_at_pauses():
    found = cut(TEXT, place(TEXT, WORDS), [(0.8, 1.2)], 20)
    assert [text for text, _, _ in found] == ["你好吗", "我很好 谢谢"]
    (_, start, end), (_, after, last) = found
    assert (start, end, after, last) == pytest.approx((0.1, 0.9, 1.1, 2.4))


def test_a_short_word_beside_a_pause_stays_with_its_phrase():
    words = [("好", 0.2, 0.5), ("这", 0.9, 0.98), ("样", 1.0, 1.2), ("吗", 1.2, 1.4)]
    found = cut("好这样吗", place("好这样吗", words), [(0.5, 0.9)], 20)
    assert [text for text, _, _ in found] == ["好", "这样吗"]


def test_a_long_phrase_is_cut_at_a_line_rather_than_inside_one():
    found = cut(TEXT, place(TEXT, WORDS), [], 5)
    assert [text for text, _, _ in found] == ["你好吗", "我很好 谢谢"]
    # Nothing is lost and nothing overlaps where there is no silence.
    assert found[0][2] == found[1][1]


def test_background_is_the_distance_between_quiet_and_loud():
    clean = np.concatenate([tone(1.0), silence(0.5)])
    hiss = np.random.default_rng(1).normal(0, 0.1, clean.size).astype(np.float32)
    assert background(clean) > 40
    assert background(clean + hiss) < 15


def test_texts_are_compared_by_sound():
    assert syllables("他，是") == syllables("她事")
    assert syllables("第3个") is None


def test_simplified_text_stays_as_it_is():
    pytest.importorskip("opencc")
    assert simplify("為什麼不知道怎麼辦") == simplify("为什么不知道怎么办") == "为什么不知道怎么办"
