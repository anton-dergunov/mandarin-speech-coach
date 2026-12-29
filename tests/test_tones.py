import pytest

from mandarin_speech_coach.phrase import parse_phrase
from mandarin_speech_coach.pinyin import NEUTRAL_TONE

THIRD, NEUTRAL = "third before third", "neutral in this word"
YI_FOURTH, YI_OTHER = "一 before a fourth tone", "一 before another tone than the fourth"
REPEATED = "often neutral when repeated"
REPEATED_THIRD = "third before third, or neutral when repeated"


@pytest.mark.parametrize(
    ("phrase", "spoken", "reasons"),
    [
        ("你好", "2 3", {0: THIRD}),
        ("我喜欢", "2 3 5/1", {0: THIRD, 2: NEUTRAL}),
        ("展览馆", "2/3 2 3", {0: THIRD, 1: THIRD}),
        ("我很好", "2/3 2 3", {0: THIRD, 1: THIRD}),
        ("你好，我很好", "2 3 2/3 2 3", {0: THIRD, 2: THIRD, 3: THIRD}),
        ("不是", "2 4", {0: "不 before a fourth tone"}),
        ("不好", "4 3", {}),
        ("好不好", "3 5/4 3", {1: "不 between two equal words"}),
        ("一个", "2 5/4", {0: YI_FOURTH, 1: "个 is often neutral"}),
        ("一起", "4 3", {0: YI_OTHER}),
        ("看一看", "4 5/2 4", {1: "一 between two equal words"}),
        ("谢谢", "4 5/4", {1: NEUTRAL}),
        ("东西", "1 5/1", {1: NEUTRAL}),
        ("想想", "2 3/5", {0: THIRD, 1: REPEATED}),
        ("姐姐", "3 5/3", {1: NEUTRAL}),
        ("小姐", "2/3 5/3", {0: "before a third that may be neutral", 1: NEUTRAL}),
    ],
)
def test_tones_as_spoken(phrase, spoken, reasons):
    check(phrase, spoken, reasons)


def check(phrase, spoken, reasons):
    syllables = parse_phrase(phrase)

    assert " ".join("/".join(map(str, one.spoken)) for one in syllables) == spoken
    assert {n: one.reason for n, one in enumerate(syllables) if one.reason} == reasons


# The tones of the words are those of CC-CEDICT. That a repeated verb is neutral, also before its
# object, and a doubled noun or adverb is not:
# https://mangolanguages.com/resources/learn/grammar/mandarin-chinese/how-to-use-reduplications-in-mandarin-chinese
@pytest.mark.parametrize(
    ("phrase", "spoken", "reasons"),
    [
        # Two words that meet in the same character
        ("今天天气很好", "1 1 1 4 2 3", {4: THIRD}),
        ("明天天气", "2 1 1 4", {}),
        ("每天天亮", "3 1 1 4", {}),
        ("星期天天气", "1 1 1 1 4", {}),
        ("工作作业", "1 4 4 4", {}),
        ("电话话费", "4 4 4 4", {}),
        ("人民民主", "2 2 2 3", {}),
        ("先生生气", "1 5/1 1 4", {1: NEUTRAL}),
        ("北京京剧", "3 1 1 4", {}),
        # A repeated verb
        ("想想办法", "2 3/5 4 3", {0: THIRD, 1: REPEATED}),
        ("听听音乐", "1 1/5 1 4", {1: REPEATED}),
        ("看看书", "4 5/4 1", {1: NEUTRAL}),
        ("皱皱眉", "4 4/5 2", {1: REPEATED}),
        ("散散步", "4 4/5 4", {1: REPEATED}),
        ("聊聊天", "2 2/5 1", {1: REPEATED}),
        ("等等", "2 3/5", {0: THIRD, 1: REPEATED}),
        ("等等我", "2 2/5 3", {0: THIRD, 1: REPEATED_THIRD}),
        ("想想你", "2 2/5 3", {0: THIRD, 1: REPEATED_THIRD}),
        # A noun after its own first character
        ("安监局局长", "1 1 2 2 3", {}),
        ("教育局局长", "4 4 2 2 3", {}),
        ("班班长", "1 1 3", {}),
        # A doubled noun or adverb
        ("天天学习", "1 1 2 2", {}),
        ("常常", "2 2", {}),
        ("慢慢走", "4 4 3", {}),
        # A correction inside a word that only the list for splitting has
        ("朋友圈", "2 5/3 1", {1: NEUTRAL}),
    ],
)
def test_of_equal_neighbours_only_a_repeated_verb_may_be_neutral(phrase, spoken, reasons):
    check(phrase, spoken, reasons)


@pytest.mark.parametrize(
    ("phrase", "pinyin"),
    [
        ("漂漂亮亮", "piao4 piao4 liang4 liang4"),
        ("仔仔细细", "zi3 zi3 xi4 xi4"),
        ("结结实实", "jie1 jie1 shi2 shi2"),
        ("吵吵嚷嚷", "chao3 chao3 rang3 rang3"),
        # The full tone returns: 大方 is da4 fang5
        ("大大方方", "da4 da4 fang1 fang1"),
        # Not from 爸妈 and 姐妹
        ("爸爸妈妈", "ba4 ba5 ma1 ma5"),
        ("姐姐妹妹", "jie3 jie5 mei4 mei5"),
        # In the dictionary with a reading of its own
        ("马马虎虎", "ma3 ma5 hu1 hu1"),
    ],
)
def test_a_doubled_adjective_is_read_like_the_adjective(phrase, pinyin):
    # The usual spoken tone, but the dictionary's where a third only changes before a third
    usual = [
        one.pinyin[:-1] + str(NEUTRAL_TONE if one.spoken[0] == NEUTRAL_TONE else one.tone)
        for one in parse_phrase(phrase)
    ]
    assert " ".join(usual) == pinyin


def test_a_doubled_adjective_with_a_third_tone_changes_like_a_repeated_verb():
    check("冷冷清清", "2 3/5 1 1", {0: THIRD, 1: REPEATED})


@pytest.mark.parametrize("phrase", ["规规矩矩", "漂漂亮亮"])
def test_the_second_syllable_of_a_doubled_adjective_may_be_neutral(phrase):
    assert parse_phrase(phrase)[1].spoken[1] == NEUTRAL_TONE  # piàopiao, see the source above


@pytest.mark.parametrize(
    "phrase", ["第一", "二十一", "一九八一", "星期一", "一月一日", "一点钟", "正月初一人们", "一"]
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
        ("亲亲热热地吃", "地", "de5"),
        ("土地", "地", "di4"),
        ("有名的大夫", "大", "dai4"),
        ("这条路很长", "长", "chang2"),
        ("时间不长吗", "长", "chang2"),
        ("他长大了", "长", "zhang3"),
    ],
)
def test_the_dictionary_reading_is_the_right_one(phrase, character, pinyin):
    assert [one.pinyin for one in parse_phrase(phrase) if one.character == character] == [pinyin]


def test_a_neutral_syllable_is_written_without_its_full_tone():
    def written(phrase, tones=None):
        return " ".join(one.written for one in parse_phrase(phrase, tones))

    assert written("妈妈") == "ma1 ma5"
    assert written("你好") == "ni3 hao3"  # a change of tone is not written
    assert written("他不是") == "ta1 bu4 shi4"
    assert written("东西") == "dong1 xi5"
    assert written("东西", "11") == "dong1 xi1"  # east and west
