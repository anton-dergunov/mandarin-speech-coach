import pytest

from mandarin_speech_coach.difference import Pair, compare
from mandarin_speech_coach.tones import SpokenSyllable, say


def pairs(target: str, heard: str) -> list[Pair]:
    return compare(say(target), say(heard))[0]


@pytest.mark.parametrize(
    ("target", "heard", "expected"),
    [
        ("我是", "我是", [Pair(0, 0), Pair(1, 1)]),
        ("我是", "我事", [Pair(0, 0), Pair(1, 1)]),
        ("我买", "我卖", [Pair(0, 0), Pair(1, 1, ("tone",))]),
        ("是", "四", [Pair(0, 0, ("initial",))]),
        ("搬", "帮", [Pair(0, 0, ("final",))]),
        ("我很好", "我好", [Pair(0, 0), Pair(1, None), Pair(2, 1)]),
        ("我好", "我很好", [Pair(0, 0), Pair(None, 1), Pair(1, 2)]),
        ("我好", "", [Pair(0, None), Pair(1, None)]),
    ],
    ids=["equal", "homophone", "tone", "initial", "final", "missing", "added", "nothing heard"],
)
def test_differences(target, heard, expected):
    assert pairs(target, heard) == expected


def test_a_near_miss_is_paired_rather_than_the_syllable_beside_it():
    # 买 was swallowed and 卖 said: 卖 belongs to 买 although 书 stands closer to the end.
    assert pairs("我买书", "我卖") == [Pair(0, 0), Pair(1, 1, ("tone",)), Pair(2, None)]


@pytest.mark.parametrize(
    ("target", "heard"),
    [("你好", "泥好"), ("你好", "拟好"), ("喜欢", "洗寰"), ("不是", "醭是")],
    ids=["second for a third", "both change", "a full tone is", "不 as second"],
)
def test_a_tone_as_spoken_is_no_mistake(target, heard):
    assert "tone" not in pairs(target, heard)[0].wrong


def test_the_same_character_is_right_whatever_the_dictionary_reads():
    target = [SpokenSyllable("行", "hang2", "h", "ang", 2, (2,), None, "hang2")]
    heard = [SpokenSyllable("行", "xing2", "x", "ing", 2, (2,), None, "xing2")]

    found, readings = compare(target, heard)

    assert found == [Pair(0, 0)]
    assert readings == target
