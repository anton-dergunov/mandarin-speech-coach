import json
from pathlib import Path

import pytest

from mandarin_speech_coach.pinyin import initial_and_final, read, with_tone_mark

PARTS = json.loads((Path(__file__).parent / "data" / "pinyin_parts.json").read_text("utf-8"))


def test_every_syllable_is_cut_into_initial_and_final():
    for bare, initial, final in PARTS["parts"]:
        assert initial_and_final(bare) == (initial, final), bare


@pytest.mark.parametrize(
    ("numbered", "marked"),
    [
        ("han4", "hàn"),
        ("hao3", "hǎo"),
        ("gou3", "gǒu"),
        ("hui4", "huì"),
        ("jiu3", "jiǔ"),
        ("xie4", "xiè"),
        ("zhuang1", "zhuāng"),
        ("xiu1", "xiū"),
        ("nü3", "nǚ"),
        ("lüe4", "lüè"),
        ("ma5", "ma"),
        ("n2", "n"),
    ],
)
def test_the_tone_mark_goes_on_the_right_vowel(numbered, marked):
    assert with_tone_mark(numbered) == marked


def test_the_words_around_a_character_choose_its_reading():
    assert [one.pinyin for one in read("银行")] == ["yin2", "hang2"]
    assert [one.pinyin for one in read("女的")] == ["nü3", "de5"]


def test_the_dictionary_tone_is_the_one_before_any_change():
    assert [one.pinyin for one in read("不是一个")] == ["bu4", "shi4", "yi1", "ge4"]


def test_a_sound_outside_the_table_is_kept_whole():
    (syllable,) = read("嗯")  # in the model's vocabulary, and read as `n2`
    assert (syllable.initial, syllable.final, syllable.tone) == ("", "n", 2)
