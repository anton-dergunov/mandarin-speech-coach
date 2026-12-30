"""The tones that a speaker would really use, which are often not those of the dictionary.

Where the rules come from, and how often they are right: ``docs/tones-and-pitch.md``.
"""

from collections.abc import Callable
from dataclasses import asdict, dataclass
from enum import StrEnum
from functools import cache
from importlib.resources import files

from pypinyin.constants import PHRASES_DICT

from mandarin_speech_coach.pinyin import NEUTRAL_TONE, Syllable, read, syllable

_LONGEST_WORD = 4
_DIGITS = frozenset("零〇一二三四五六七八九十")
_ENDS_IN_ONE = frozenset(
    {"统一", "唯一", "万一", "单一", "专一", "之一", "周一", "星期一", "礼拜一"}
)
_COUNTS = _DIGITS | frozenset("两几百千万这那每半")
_PRONOUNS = frozenset("我你您他她它")
_BEFORE_MUST = _PRONOUNS | frozenset("们也就只还都又")
_DEGREES = frozenset("很太真最更不挺好多么")
_ALONE = {
    "切": "qie1",
    "佛": "fo2",
    "尽": "jin4",
    "弹": "tan2",
    "拽": "zhuai4",
    "教": "jiao1",
    "没": "mei2",
}
"""The reading of CC-CEDICT for the character as a word of its own, where `pypinyin` gives another."""
_TWO_WORDS = {"说中": "文国午秋", "没收": "到拾听看", "做作": "业文"}
"""Rarely one word before these characters: 说中文 is 说 and 中文, not 说中 (to hit the mark) and 文."""
_CUT_BY_HAND = {
    f"{one}啤酒吧": (reading, "pi2", "jiu3", "ba5")
    for one, reading in (("瓶", "ping2"), ("杯", "bei1"))
}
"""Two bottles of beer, not a bar."""
_NEEDED = frozenset("找走去做买问等想说看学写")
"""Verbs before which a 得 that begins the sentence is "must"."""
_CAN_DRY = ("衣服", "裤子", "袜子", "头发", "鞋", "毛巾", "油漆")
_PARTICLES = frozenset("得吧")
"""Another word than the same character with its full tone, which is no second answer then."""
_FINAL_PARTICLES = {"哦": "o5", "哟": "yo5", "喽": "lou5", "咧": "lie5", "哩": "li5", "耶": "ye5"}


class Reason(StrEnum):
    """Why a syllable is not simply said with the tone of the dictionary. The page explains each."""

    THIRD_BEFORE_THIRD = "third before third"
    BEFORE_A_NEUTRAL_THIRD = "before a third that may be neutral"
    THIRD_OR_REPEATED = "third before third, or neutral when repeated"
    YI_BETWEEN_EQUALS = "一 between two equal words"
    YI_BEFORE_FOURTH = "一 before a fourth tone"
    YI_BEFORE_OTHERS = "一 before another tone than the fourth"
    BU_BETWEEN_EQUALS = "不 between two equal words"
    BU_BEFORE_FOURTH = "不 before a fourth tone"
    NEUTRAL_IN_WORD = "neutral in this word"
    REPEATED = "often neutral when repeated"
    GE = "个 is often neutral"
    TWO_READINGS = "two readings"
    GIVEN = "given by hand"


@dataclass(frozen=True)
class SpokenSyllable(Syllable):
    spoken: tuple[int, ...]
    """The accepted tones, the usual one first. ``tone`` is the one of the dictionary."""
    reason: Reason | None
    """Why ``spoken`` is not simply the dictionary's tone."""
    written: str
    """As dictionaries write it in this word: ``ma5`` in 妈妈, where ``pinyin`` has the full tone."""


def say(characters: str) -> list[SpokenSyllable]:
    """Characters without a break between them, with the tones as they are spoken."""
    words = split(characters)
    word_of = [number for number, word in enumerate(words) for _ in word]
    # Readings come from the words that have one: 朋友 in 朋友圈, which is one word for `split`.
    read_as = _longest_matches(characters, _has_reading)
    listed = [one for word in read_as for one in corrections().get(word, (None,) * len(word))]
    adjectives = _doubled_adjectives(characters)
    for start, (first, second) in adjectives.items():
        listed[start : start + 4] = [first, first, second, second]
    single = [len(word) == 1 for word in read_as for _ in word]
    syllables = []
    neutral = set()
    for position, (one, correction) in enumerate(zip(read(characters), listed, strict=True)):
        alone = single[position] and (
            len(words[word_of[position]]) == 1 or characters[position:].startswith(("着", "得着"))
        )
        reading = correction or (_reading_alone(characters, position) if alone else None)
        if one.character == "地" and position - 4 in adjectives:
            reading = "de5"  # 亲亲热热地吃, where 热地 looks like a word
        if reading and reading != one.pinyin:
            becomes_neutral = reading == f"{one.pinyin[:-1]}{NEUTRAL_TONE}"
            if becomes_neutral and correction and one.character not in _PARTICLES:
                neutral.add(position)  # it keeps its full tone as a second answer
            else:
                one = syllable(one.character, reading)
        syllables.append(one)

    spoken: list[tuple[int, ...]] = [(one.tone,) for one in syllables]
    reasons: list[Reason | None] = [None] * len(syllables)
    last = len(syllables) - 1

    def set_tones(position: int, reason: Reason, *tones: int) -> None:
        spoken[position], reasons[position] = tuple(dict.fromkeys(tones)), reason

    for position, one in enumerate(syllables):
        word = words[word_of[position]]
        inside = 0 < position < last
        between_equals = inside and characters[position - 1] == characters[position + 1]
        # 想想, 皱皱眉 and 规规矩矩, but not 今天天气 or 教育局局长.
        starts_word = position > 0 and word_of[position - 1] != word_of[position]
        doubled = starts_word and words[word_of[position] - 1] == one.character
        both_doubled = position + 2 <= last and characters[position + 1] == characters[position + 2]
        repeated = doubled and (word == one.character or word in _verbs() or both_doubled)
        if position - 1 in adjectives:
            repeated = True  # 漂 in 漂漂亮亮, however it was split
        elif position - 3 in adjectives:
            repeated = False  # the last 亮 keeps its full tone
        before_fourth = position < last and syllables[position + 1].tone == 4
        changed = 2 if before_fourth else 4
        # 初一 is a date, but 一 in 当初一直 is not.
        number = word == "初一" or _is_number(characters, position)
        if one.character == "一" and position < last and not number:
            if between_equals:
                set_tones(position, Reason.YI_BETWEEN_EQUALS, NEUTRAL_TONE, changed)
            elif before_fourth:
                set_tones(position, Reason.YI_BEFORE_FOURTH, 2)
            else:
                set_tones(position, Reason.YI_BEFORE_OTHERS, 4)
        elif one.character == "不" and between_equals:
            set_tones(position, Reason.BU_BETWEEN_EQUALS, NEUTRAL_TONE, changed)
        elif one.character == "不" and before_fourth:
            set_tones(position, Reason.BU_BEFORE_FOURTH, 2)
        elif one.character == "个" and (word == "个" or not word.startswith("个")):
            set_tones(position, Reason.GE, NEUTRAL_TONE, 4)
        elif word == "为":
            set_tones(position, Reason.TWO_READINGS, 2, 4)
        elif characters == "哦":  # surprised, or having understood
            set_tones(position, Reason.TWO_READINGS, 2, 4)
        elif position in neutral:
            set_tones(position, Reason.NEUTRAL_IN_WORD, NEUTRAL_TONE, one.tone)
        elif repeated and one.character not in _DIGITS:
            if one.tone != NEUTRAL_TONE:
                set_tones(position, Reason.REPEATED, one.tone, NEUTRAL_TONE)

    for position in range(last):
        if spoken[position][0] != 3 or syllables[position + 1].tone != 3:
            continue
        in_a_word = word_of[position] == word_of[position + 1]
        if NEUTRAL_TONE in spoken[position + 1]:
            # 小姐 is 2-3 or 2-5, but 耳朵 is 3-5, and so is 姐姐 always. 想想 is 2-3 or 2-5.
            if not in_a_word or position in adjectives:
                set_tones(position, Reason.THIRD_BEFORE_THIRD, 2)
            elif characters[position] != characters[position + 1]:
                set_tones(position, Reason.BEFORE_A_NEUTRAL_THIRD, 2, 3)
        elif NEUTRAL_TONE in spoken[position]:  # 等等我
            set_tones(position, Reason.THIRD_OR_REPEATED, 2, NEUTRAL_TONE)
        elif position + 2 > last or spoken[position + 2][0] != 3:
            set_tones(position, Reason.THIRD_BEFORE_THIRD, 2)
        elif in_a_word or len(words[word_of[position]]) == len(words[word_of[position + 1]]) == 1:
            set_tones(position, Reason.THIRD_BEFORE_THIRD, 2, 3)
        else:
            set_tones(position, Reason.THIRD_BEFORE_THIRD, 3, 2)

    return [
        SpokenSyllable(
            **asdict(one),
            spoken=tones,
            reason=reason,
            written=with_tone(one, NEUTRAL_TONE)
            if reason is Reason.NEUTRAL_IN_WORD
            else one.pinyin,
        )
        for one, tones, reason in zip(syllables, spoken, reasons, strict=True)
    ]


def with_tone(syllable: Syllable, tone: int) -> str:
    return f"{syllable.pinyin[:-1]}{tone}"


def split(characters: str) -> list[str]:
    """Into words: always the longest known one."""
    return _longest_matches(characters, lambda word: _has_reading(word) or word in _more_words())


def _longest_matches(characters: str, known: Callable[[str], bool]) -> list[str]:
    words = []
    while characters:
        lengths = range(min(_LONGEST_WORD, len(characters)), 1, -1)
        length = next(
            (
                length
                for length in lengths
                if known(characters[:length])
                and characters[length : length + 1]
                not in tuple(_TWO_WORDS.get(characters[:length], ()))
            ),
            1,
        )
        words.append(characters[:length])
        characters = characters[length:]
    return words


def _has_reading(word: str) -> bool:
    return word in PHRASES_DICT or word in corrections()


@cache
def corrections() -> dict[str, tuple[str, ...]]:
    """Words that ``pypinyin`` reads otherwise than CC-CEDICT, with the reading of the latter."""
    return {word: tuple(readings) for word, *readings in _rows("words.txt")} | _CUT_BY_HAND


@cache
def _more_words() -> frozenset[str]:
    """Words that only ``split`` needs, because ``pypinyin`` reads them right without a list."""
    return frozenset(word for (word,) in _rows("split.txt"))


@cache
def _verbs() -> frozenset[str]:
    """皱眉, which can be repeated as 皱皱眉, but not 局长."""
    return frozenset(word for (word,) in _rows("verbs.txt"))


def _rows(name: str) -> list[list[str]]:
    text = (files("mandarin_speech_coach") / "data" / name).read_text("utf-8")
    return [line.split() for line in text.splitlines() if line and not line.startswith("#")]


def _doubled_adjectives(characters: str) -> dict[int, tuple[str, str]]:
    """Where 漂漂亮亮 begins, with the readings of 漂 and 亮 in 漂亮."""
    found = {}
    for start in range(len(characters) - 3):
        doubled = characters[start : start + 4]
        first, second = doubled[0], doubled[2]
        word = first + second
        if doubled != first * 2 + second * 2 or first == second or _has_reading(doubled):
            continue
        if not (_has_reading(word) or word in _more_words()):
            continue
        readings = _readings(word)
        pairs = zip(word, readings, strict=True)
        if any(_readings(one * 2) == (own, f"{own[:-1]}{NEUTRAL_TONE}") for one, own in pairs):
            continue  # 爸爸妈妈 is not made from 爸妈
        full = read(second)[0].pinyin
        if readings[1] == f"{full[:-1]}{NEUTRAL_TONE}":  # 方 in 大方, but not in 大大方方
            readings = (readings[0], full)
        found[start] = (readings[0], readings[1])
    return found


def _readings(word: str) -> tuple[str, ...]:
    return corrections().get(word) or tuple(one.pinyin for one in read(word))


def _reading_alone(characters: str, position: int) -> str | None:
    """For a character that is no part of a longer word, where ``pypinyin`` is often wrong."""
    one = characters[position]
    before, after = characters[:position], characters[position + 1 :]
    if characters == "长":
        return "chang2"
    if one in _ALONE:
        return _ALONE[one]
    if one == "量" and after.startswith(("一", "了", "体", "血", "身")):  # 量一下, but 量很大
        return "liang2"
    if one == "待" and after.startswith(("一", "在", "了", "着", "几")):  # to stay, not to wait
        return "dai1"
    if one == "觉" and "睡" in before[-5:]:  # 睡好觉, 睡了一觉
        return "jiao4"
    if one == "干" and not after and any(thing in before for thing in _CAN_DRY):  # 衣服还没干
        return "gan1"
    if one == "得" and not before:
        return "dei3" if after[:1] in _NEEDED else None  # 得找人, but 得奖
    if not before:
        return None
    if one == "只" and before[-1] in _COUNTS:
        return "zhi1"
    if one == "得":  # 你得听我的, but 冷得发抖
        return "dei3" if before[-1] in _BEFORE_MUST else "de5"
    if one == "着" and before[-1] in "不得":  # 睡不着
        return "zhao2"
    if one == "长" and before[-1] in _DEGREES:  # 路很长 and 多长时间, but 他很长个儿
        return "chang2" if not after or after[0] in "的了吗吧时" else None
    if one == "地" and after:
        return "de5"
    return None if after else _FINAL_PARTICLES.get(one)


def _is_number(characters: str, position: int) -> bool:
    """Whether 一 counts or orders: 第一, 十一, 一九八一, 一号. There it keeps its first tone."""
    before, after = characters[:position], characters[position + 1 :]
    if before.endswith(("第", "月", *_DIGITS)) or after.startswith((*_DIGITS, "月", "号")):
        return True
    if after.startswith("点"):  # 一点零 and 一点钟, but not 一点儿
        return after[1:].startswith((*_DIGITS, "钟", "半"))
    return any((before + "一").endswith(word) for word in _ENDS_IN_ONE)
