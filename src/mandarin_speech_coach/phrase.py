"""The target phrase, as the syllables that should be heard."""

import unicodedata
from dataclasses import asdict, dataclass

from mandarin_speech_coach.errors import PhraseError
from mandarin_speech_coach.pinyin import Syllable, is_chinese, read

_BREAKS = frozenset("，。！？；：、…—,.!?;:")


@dataclass(frozen=True)
class PhraseSyllable(Syllable):
    break_after: bool
    """Punctuation follows at which a speaker may pause. Quotes and brackets do not count."""


def parse_phrase(text: str) -> list[PhraseSyllable]:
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

    # A reading depends on the words around a character, but not across a break.
    stretches = [""]
    for one in text:
        if is_chinese(one):
            stretches[-1] += one
        elif one in _BREAKS and stretches[-1]:
            stretches.append("")
    stretches = [one for one in stretches if one]
    if not stretches:
        raise PhraseError("The phrase has no Chinese characters.")

    syllables = []
    for number, stretch in enumerate(stretches, 1):
        for position, syllable in enumerate(read(stretch), 1):
            at_break = position == len(stretch) and number < len(stretches)
            syllables.append(PhraseSyllable(**asdict(syllable), break_after=at_break))
    return syllables


def require_known(syllables: list[PhraseSyllable], vocabulary: frozenset[str]) -> None:
    unknown = [one.character for one in syllables if one.character not in vocabulary]
    if unknown:
        raise PhraseError(
            f"The speech model does not know {_quoted(list(dict.fromkeys(unknown)))}. "
            "It lacks some everyday characters and nearly all traditional ones. Try another word."
        )


def _quoted(characters: list[str]) -> str:
    return ", ".join(f"“{one}”" for one in characters)
