"""The reader and the dictionary of tools/mfa. The program itself runs in Docker, not here."""

import json
from pathlib import Path

import pytest
from mfa import as_words, has_initial, read_textgrid

from mandarin_speech_coach.pinyin import initial_and_final

DATA = Path(__file__).parent / "data"
GUIDE = Path(__file__).parents[1] / "web" / "src" / "guide"
DICTIONARY = Path(__file__).parents[1] / "tools" / "mfa" / "syllables.dict"

# MFA's sounds for each initial. Some have a form of their own before i, u and ü.
SOUNDS = {
    "b": "p pʲ pʷ",
    "p": "pʰ pʲ pʷ",
    "m": "m mʲ",
    "f": "f",
    "d": "t tʲ tʷ",
    "t": "tʰ tʲ tʷ",
    "n": "n ɲ",
    "l": "l ʎ",
    "g": "k kʷ",
    "k": "kʰ kʷ",
    "h": "x xʷ",
    "j": "tɕ tɕʷ",
    "q": "tɕʰ tɕʷ",
    "x": "ɕ ɕʷ",
    "zh": "ʈʂ",
    "ch": "ʈʂʰ",
    "sh": "ʂ",
    "r": "ʐ",
    "z": "ts",
    "c": "tsʰ",
    "s": "s",
}


def entries() -> list[tuple[str, list[str]]]:
    lines = DICTIONARY.read_text(encoding="utf-8").splitlines()
    return [(word, phones.split()) for word, phones in (line.split("\t") for line in lines)]


def test_the_sounds_of_every_syllable_begin_with_its_initial():
    for word, phones in entries():
        initial, _ = initial_and_final(word[:-1].replace("v", "ü"))
        if word[:-1] == "ri":  # one long sound to MFA
            assert not has_initial(phones)
        elif initial:
            assert has_initial(phones) and phones[0] in SOUNDS[initial].split(), word
        else:
            assert not has_initial(phones), word


def test_every_syllable_is_in_the_dictionary_in_every_tone():
    known = {word for word, _ in entries()}
    parts = json.loads((GUIDE / "syllables.json").read_text("utf-8"))["parts"]
    wanted = {f"{bare.replace('ü', 'v')}{tone}" for bare, *_ in parts for tone in range(1, 6)}
    assert wanted <= known


def test_a_phrase_becomes_words_of_the_dictionary():
    assert as_words("女的，嗯！") == "nv3 de5 n2"


def test_a_textgrid_gives_syllables_with_their_sounds():
    syllables = read_textgrid((DATA / "machine-learning.TextGrid").read_text("utf-8"))

    assert " ".join(one.pinyin for one in syllables) == "wo3 xi3 huan1 ji1 qi4 xue2 xi2"
    third = syllables[2]
    assert (third.start, third.end) == pytest.approx((0.71, 0.94))
    assert [one.label for one in third.phones] == ["xʷ", "a˥", "n"]
    assert third.phones[0].start == third.start and third.phones[-1].end == third.end
