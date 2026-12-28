import pytest

from mandarin_speech_coach.phrase import parse_phrase

THIRD, NEUTRAL = "third before third", "neutral in this word"
YI_FOURTH, YI_OTHER = "一 before a fourth tone", "一 before another tone than the fourth"


@pytest.mark.parametrize(
    ("phrase", "spoken", "reasons"),
    [
        ("你好", "2 3", {0: THIRD}),
        ("我喜欢", "2 3 5/1", {0: THIRD, 2: NEUTRAL}),
        ("展览馆", "2/3 2 3", {0: THIRD, 1: THIRD}),
        ("我很好", "2/3 2 3", {0: THIRD, 1: THIRD}),
        ("你好，我很好", "2 3 2/3 2 3", {0: THIRD, 2: THIRD, 3: THIRD}),
        ("不是", "2 5/4", {0: "不 before a fourth tone", 1: NEUTRAL}),
        ("不好", "4 3", {}),
        ("好不好", "3 5/4 3", {1: "不 between two equal words"}),
        ("一个", "2 5/4", {0: YI_FOURTH, 1: "个 is often neutral"}),
        ("一起", "4 3", {0: YI_OTHER}),
        ("看一看", "4 5/2 4", {1: "一 between two equal words"}),
        ("谢谢", "4 5/4", {1: NEUTRAL}),
        ("东西", "1 5/1", {1: NEUTRAL}),
        ("想想", "2 3/5", {0: THIRD, 1: "often neutral when repeated"}),
        ("姐姐", "3 5/3", {1: NEUTRAL}),
        ("小姐", "2/3 5/3", {0: "before a third that may be neutral", 1: NEUTRAL}),
    ],
)
def test_tones_as_spoken(phrase, spoken, reasons):
    syllables = parse_phrase(phrase)

    assert " ".join("/".join(map(str, one.spoken)) for one in syllables) == spoken
    assert {n: one.reason for n, one in enumerate(syllables) if one.reason} == reasons


@pytest.mark.parametrize(
    "phrase", ["第一", "二十一", "一九八一", "星期一", "一月一日", "一点钟", "一"]
)
def test_a_number_or_an_order_keeps_the_first_tone_of_yi(phrase):
    assert {one.spoken for one in parse_phrase(phrase) if one.character == "一"} == {(1,)}


@pytest.mark.parametrize(
    ("phrase", "character", "pinyin"),
    [
        ("桌子", "子", "zi5"),
        ("男子", "子", "zi3"),
        ("照片", "片", "pian4"),
        ("五只猫", "只", "zhi1"),
        ("我教你", "教", "jiao1"),
        ("教育", "教", "jiao4"),
        ("你得听我的", "得", "dei3"),
        ("他冷得发抖", "得", "de5"),
        ("慢慢地走", "地", "de5"),
        ("土地", "地", "di4"),
    ],
)
def test_the_dictionary_reading_is_the_right_one(phrase, character, pinyin):
    assert [one.pinyin for one in parse_phrase(phrase) if one.character == character] == [pinyin]
