import json
from itertools import product
from pathlib import Path

from mandarin_speech_coach.phrase import parse_phrase
from mandarin_speech_coach.phrases import collection, practises
from mandarin_speech_coach.reference import _tidy


def test_what_a_phrase_practises_is_what_is_said():
    found = practises("你好，绿色")

    assert found.tone_pairs == {(2, 3), (4, 4)}  # not 3-3, and nothing across the pause
    assert found.initials == {"n", "h", "l", "s"}
    assert "ü" in found.finals
    assert found.length == 4


def test_every_phrase_can_be_read_and_is_there_once():
    texts = [one.text for one in collection()]

    assert all(parse_phrase(one) for one in texts)
    assert texts == [_tidy(one) for one in texts]  # as the store names them
    assert len({one.rstrip("？！") for one in texts}) == len(texts)
    assert all(one.meaning and one.group for one in collection())


def test_every_sound_of_the_guide_has_its_phrases():
    guide = json.loads(Path("web/src/guide/guide.json").read_text("utf-8"))
    syllables = json.loads(Path("web/src/guide/syllables.json").read_text("utf-8"))["parts"]
    found = [practises(one.text) for one in collection()]
    initials = {initial for _, initial, _ in syllables if initial}

    assert set(guide["words"]) <= {one.text.rstrip("？") for one in collection()}
    for initial in initials:
        assert sum(initial in one.initials for one in found) >= 50, initial
    # Two third tones together become a second and a third.
    for pair in set(product(range(1, 6), repeat=2)) - {(3, 3)}:
        assert sum(pair in one.tone_pairs for one in found) >= 50, pair
