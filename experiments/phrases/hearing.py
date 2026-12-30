"""Whether what a recognizer wrote down is the phrase: the same sounds, whatever the characters."""

import re
from collections.abc import Iterator
from itertools import product

from mandarin_speech_coach.errors import PhraseError
from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase

_DIGITS = "零一二三四五六七八九"
_UNITS = ("", "十", "百", "千")
_OWN_WORDS = ("女儿", "儿子", "儿童", "幼儿", "婴儿")
"""Here 儿 is a syllable, and not only an r at the end of the one before."""
_MOST_READINGS = 200


def as_written(phrase: str, heard: str) -> bool:
    """Numbers may be digits, and 一点 may be 一点儿, which recognizers often confuse."""
    wanted = without_r(phrase)
    return any(_same(wanted, without_r(one)) for one in readings(heard))


def repeated(phrase: str, heard: str) -> bool:
    """Whether it was said twice or more, and nothing else. Gemini does that with short words when it
    is asked to speak slowly."""
    if as_written(phrase, heard):
        return False
    wanted = without_r(phrase)
    try:
        length = len(parse_phrase(wanted))
        times = {len(parse_phrase(without_r(one))) / length for one in readings(heard)}
    except PhraseError:
        return False
    # A comma, or the end of one would change the tones of the next.
    return any(as_written("，".join([wanted] * int(n)), heard) for n in times if n in (2, 3, 4))


def readings(heard: str) -> Iterator[str]:
    """`8:30` as 八点三十 and 八点半, `2个` as 二个 and 两个, `110` as 一百一十 and 一一零."""
    heard = re.sub(r"(\d):30", r"\1点半", heard) if ":30" in heard else heard
    heard = re.sub(r"(\d):(\d)", r"\1点\2", heard)
    parts = re.split(r"(\d+)", heard)
    choices = [number(one) if one.isdecimal() and one.isascii() else [one] for one in parts]
    for count, chosen in enumerate(product(*choices)):
        if count == _MOST_READINGS:
            return
        yield "".join(chosen)


def number(digits: str) -> list[str]:
    one_by_one = "".join(_DIGITS[int(one)] for one in digits)
    found = [one_by_one, one_by_one.replace("一", "幺")]
    if len(digits) <= 4 and int(digits):
        text, gap = "", False
        for place, digit in zip(range(len(digits) - 1, -1, -1), digits, strict=True):
            if digit == "0":
                gap = bool(text)
                continue
            text += ("零" if gap else "") + _DIGITS[int(digit)] + _UNITS[place]
            gap = False
        found.append(text)
        if 10 <= int(digits) < 20:
            found.append(text[1:])  # 十五, not 一十五
        found.append(re.sub(r"^二(?=[百千]|$)", "两", text))
    return list(dict.fromkeys(found))


def without_r(text: str) -> str:
    kept = "|".join(_OWN_WORDS)
    return re.sub(rf"({kept})|(?<=[^\W\d_])儿", lambda found: found[1] or "", text)


def _same(wanted: str, heard: str) -> bool:
    try:
        ours, theirs = parse_phrase(wanted), parse_phrase(heard)
    except PhraseError:
        return False
    return len(ours) == len(theirs) and all(map(_alike, ours, theirs))


def _alike(one: PhraseSyllable, other: PhraseSyllable) -> bool:
    """The same sound, with a tone that either may have."""
    tones = {one.tone, *one.spoken} & {other.tone, *other.spoken}
    return one.pinyin[:-1] == other.pinyin[:-1] and bool(tones)
