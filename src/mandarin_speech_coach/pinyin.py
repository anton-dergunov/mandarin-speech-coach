"""Syllables: a reading such as ``xi3``, cut into initial, final and tone.

The spelling rules and the placing of tone marks come from the owner's Acervo
(https://github.com/anton-dergunov/acervo-llm-dictionary), with their test cases.
"""

from dataclasses import dataclass

from pypinyin import Style, lazy_pinyin

NEUTRAL_TONE = 5

_INITIALS = tuple("zh ch sh b p m f d t n l g k h j q x r z c s".split())
_MARKS = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


@dataclass(frozen=True)
class Syllable:
    character: str
    pinyin: str
    """With the tone as a digit, 5 for neutral: ``xi3``, ``lü4``, ``ma5``."""
    initial: str
    """Empty when the syllable has none."""
    final: str
    """In full spelling, so that equal sounds are equal: ``iou`` in both ``you`` and ``liu``."""
    tone: int


def is_chinese(character: str) -> bool:
    return "\u3400" <= character <= "\u9fff"


def read(characters: str) -> list[Syllable]:
    """The dictionary reading of Chinese characters, chosen by the words that they form."""
    # `pypinyin` gives 一 and 不 the tones that they take in some words: 不是 as `bu2 shi4`.
    own = {"一": "yi1", "不": "bu4"}
    readings = lazy_pinyin(
        characters, style=Style.TONE3, neutral_tone_with_five=True, v_to_u=True, errors=list
    )
    return [
        syllable(character, own.get(character, reading))
        for character, reading in zip(characters, readings, strict=True)
    ]


def syllable(character: str, pinyin: str) -> Syllable:
    bare, tone = pinyin[:-1], pinyin[-1]
    if not bare or tone not in "12345":  # a character that the dictionary does not have
        return Syllable(character, pinyin, "", pinyin, NEUTRAL_TONE)
    initial, final = initial_and_final(bare)
    return Syllable(character, pinyin, initial, final, int(tone))


def initial_and_final(bare: str) -> tuple[str, str]:
    """``zhuang`` → (``zh``, ``uang``), with the spelling rules undone: ``you`` → (````, ``iou``).

    A sound outside the table, such as the ``n`` of 嗯, becomes a final as a whole.
    """
    initial = next((one for one in _INITIALS if bare.startswith(one)), "")
    final = bare[len(initial) :]
    if not final:
        return "", bare
    if bare[0] == "y":
        rest = bare[1:]
        if rest.startswith("u"):
            final = "ü" + rest[1:]  # yu yue yuan yun
        elif rest.startswith("i"):
            final = rest  # yi yin ying
        else:
            final = "i" + rest  # ya ye yao you yan yang yong
    elif bare[0] == "w":
        rest = bare[1:]
        final = rest if rest.startswith("u") else "u" + rest
    if initial in ("j", "q", "x") and final.startswith("u"):
        final = "ü" + final[1:]
    if initial in ("b", "p", "m", "f") and final == "o":
        final = "uo"
    return initial, {"iu": "iou", "ui": "uei", "un": "uen"}.get(final, final)


def with_tone_mark(pinyin: str) -> str:
    """``xi3`` → ``xǐ``. The neutral tone has no mark."""
    bare, tone = pinyin[:-1], pinyin[-1]
    if tone not in "1234":
        return bare if tone == "5" else pinyin
    vowel = _marked_vowel(bare)
    if vowel is None:
        return bare
    return bare[:vowel] + _MARKS[bare[vowel]][int(tone) - 1] + bare[vowel + 1 :]


def _marked_vowel(bare: str) -> int | None:
    for vowel in ("a", "e", "ou"):
        if vowel in bare:
            return bare.index(vowel)
    return max((index for index, letter in enumerate(bare) if letter in _MARKS), default=None)
