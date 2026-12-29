"""What the page's guide says fits what the library knows."""

import json
from pathlib import Path

import pytest

from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase
from mandarin_speech_coach.reference import reading
from mandarin_speech_coach.tones import Reason

FOLDER = Path(__file__).parents[1] / "web" / "src" / "guide"
GUIDE = json.loads((FOLDER / "guide.json").read_text("utf-8"))
SOUNDS = [(part, id, one) for part in ("initial", "final") for id, one in GUIDE[f"{part}s"].items()]
TEXTS = [one for _, _, one in SOUNDS] + [*GUIDE["tones"].values(), *GUIDE["rules"].values()]


def parts(syllable: PhraseSyllable) -> dict[str, str]:
    """Named as the page names them."""
    final = syllable.final
    if final == "i" and syllable.initial in ("zh", "ch", "sh", "r"):
        final = "i-zh"
    elif final == "i" and syllable.initial in ("z", "c", "s"):
        final = "i-z"
    return {"initial": syllable.initial, "final": final, "tone": str(syllable.spoken[0])}


def test_every_word_is_read_as_the_library_reads_it():
    for text, word in GUIDE["words"].items():
        syllables = parse_phrase(text)
        # As dictionaries write it: `ma1 ma5`, where the library keeps the full tone beside it.
        written = [
            said if one.reason is Reason.NEUTRAL_IN_WORD else one.pinyin
            for one, said in zip(syllables, reading(syllables), strict=True)
        ]
        assert " ".join(written) == word["pinyin"], text
        assert " ".join(reading(syllables)) == word.get("spoken", word["pinyin"]), text


def test_every_word_is_used_and_has_the_sound_or_tone_that_it_stands_for():
    used = {word for one in GUIDE["pairs"] for word in one["words"]}
    for part, id, one in [*SOUNDS, *(("tone", id, one) for id, one in GUIDE["tones"].items())]:
        for word in one["words"]:
            assert id in [parts(syllable)[part] for syllable in parse_phrase(word)], (id, word)
        used.update(one["words"])
    used.update(word for one in GUIDE["rules"].values() for word in one["words"])
    assert used == set(GUIDE["words"])


def test_a_pair_differs_in_one_part_only():
    for pair in GUIDE["pairs"]:
        (one,), (other,) = (parse_phrase(word) for word in pair["words"])
        assert [parts(one)[pair["part"]], parts(other)[pair["part"]]] == pair["between"], pair
        differ = [
            name
            for name, same in {
                "initial": one.initial == other.initial,
                "final": one.final == other.final,  # the i of qi and chi is one letter
                "tone": one.spoken == other.spoken,
            }.items()
            if not same
        ]
        assert differ == [pair["part"]], pair


@pytest.mark.parametrize("reason", [one for one in Reason if one is not Reason.GIVEN])
def test_every_reason_for_a_tone_is_explained_once(reason):
    explained = [*GUIDE["rules"].values(), *GUIDE["tones"].values()]
    assert sum(reason in one.get("reasons", []) for one in explained) == 1


def test_no_text_without_a_source():
    for one in TEXTS:
        assert one["sources"] and set(one["sources"]) <= set(GUIDE["sources"]), one


def test_every_recording_is_there_and_has_an_author_and_a_licence():
    files = {one["file"] for one in GUIDE["recordings"].values()}
    assert files == {one.name for one in (FOLDER / "recordings").glob("*.ogg")}
    for one in GUIDE["recordings"].values():
        assert one["author"] and one["licence"].startswith("CC BY") and one["licenceUrl"]
    for part, id, one in SOUNDS:
        pinyin = one["recording"]
        assert pinyin in GUIDE["recordings"]
        if part == "initial":
            assert pinyin.startswith(id)
    for tone, one in GUIDE["tones"].items():
        assert one["recording"] in GUIDE["recordings"] and one["recording"].endswith(tone)
