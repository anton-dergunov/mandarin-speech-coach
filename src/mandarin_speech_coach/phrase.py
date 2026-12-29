"""The target phrase, as the syllables that should be heard."""

import unicodedata
from dataclasses import asdict, dataclass, replace

from mandarin_speech_coach.errors import PhraseError
from mandarin_speech_coach.pinyin import NEUTRAL_TONE, is_chinese
from mandarin_speech_coach.tones import Reason, SpokenSyllable, say, split, with_tone

_BREAKS = frozenset("，。！？；：、…—,.!?;:")


@dataclass(frozen=True)
class PhraseSyllable(SpokenSyllable):
    break_after: bool
    """Punctuation follows at which a speaker may pause. Quotes and brackets do not count."""
    word: int
    """The number of its word in the phrase, from 0. Syllables of one word share it."""


def parse_phrase(text: str, tones: str | None = None) -> list[PhraseSyllable]:
    """``tones`` states them by hand, a digit for each syllable: 东西 as ``11`` is east and west."""
    text = unicodedata.normalize("NFC", text)
    unreadable = [
        one
        for one in dict.fromkeys(text)
        if not is_chinese(one) and not one.isspace() and unicodedata.category(one)[0] != "P"
    ]
    if unreadable:
        raise PhraseError(
            f"Cannot read {_quoted(unreadable)}. Write the phrase in Chinese characters only, "
            "numbers too (三, not 3)."
        )

    parts = stretches(text)
    if not parts:
        raise PhraseError("The phrase has no Chinese characters.")

    syllables: list[PhraseSyllable] = []
    words = 0
    for number, part in enumerate(parts, 1):
        word_of = [words + at for at, word in enumerate(split(part)) for _ in word]
        words = word_of[-1] + 1
        for position, (syllable, word) in enumerate(zip(say(part), word_of, strict=True), 1):
            at_break = position == len(part) and number < len(parts)
            syllables.append(PhraseSyllable(**asdict(syllable), break_after=at_break, word=word))
    if tones is None:
        return syllables
    if len(tones) != len(syllables) or not set(tones) <= set("12345"):
        raise PhraseError(
            f"The tones “{tones}” do not fit the phrase. It has {len(syllables)} syllables, and "
            "each needs a digit from 1 to 5, where 5 is the neutral tone."
        )
    return [
        replace(
            one,
            spoken=(int(tone),),
            reason=None if int(tone) == one.tone else Reason.GIVEN,
            written=with_tone(one, NEUTRAL_TONE) if tone == str(NEUTRAL_TONE) else one.pinyin,
        )
        for one, tone in zip(syllables, tones, strict=True)
    ]


def stretches(text: str) -> list[str]:
    """The Chinese characters between breaks. Neither a reading nor a tone reaches across one."""
    parts = [""]
    for one in text:
        if is_chinese(one):
            parts[-1] += one
        elif one in _BREAKS and parts[-1]:
            parts.append("")
    return [one for one in parts if one]


def require_known(syllables: list[PhraseSyllable], vocabulary: frozenset[str]) -> None:
    unknown = [one.character for one in syllables if one.character not in vocabulary]
    if unknown:
        raise PhraseError(
            f"The speech model does not know {_quoted(list(dict.fromkeys(unknown)))}. "
            "It lacks some everyday characters and nearly all traditional ones. Try another word."
        )


def _quoted(characters: list[str]) -> str:
    return ", ".join(f"“{one}”" for one in characters)
