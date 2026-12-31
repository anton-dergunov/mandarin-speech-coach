"""What the page's guide says fits what the library knows."""

import json
from pathlib import Path

import pytest

from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase
from mandarin_speech_coach.recordings import instead_of
from mandarin_speech_coach.reference import VOICES, reading, voice_named
from mandarin_speech_coach.tones import Reason

FOLDER = Path(__file__).parents[1] / "web" / "src" / "guide"
GUIDE = json.loads((FOLDER / "guide.json").read_text("utf-8"))
SOUNDS = [(part, id, one) for part in ("initial", "final") for id, one in GUIDE[f"{part}s"].items()]
SYLLABLES = json.loads((FOLDER / "syllables.json").read_text("utf-8"))["parts"]
TEXTS = [one for _, _, one in SOUNDS] + [*GUIDE["tones"].values(), *GUIDE["rules"].values()]


def page_of(initial: str, final: str) -> str:
    """One letter i for three sounds."""
    if final == "i" and initial in ("zh", "ch", "sh", "r"):
        return "i-zh"
    return "i-z" if final == "i" and initial in ("z", "c", "s") else final


def parts(syllable: PhraseSyllable) -> dict[str, str]:
    """Named as the page names them."""
    final = page_of(syllable.initial, syllable.final)
    return {"initial": syllable.initial, "final": final, "tone": str(syllable.spoken[0])}


def test_every_syllable_leads_to_its_sounds_and_no_sound_is_left_over():
    assert {initial for _, initial, _ in SYLLABLES} - {""} == set(GUIDE["initials"])
    assert {page_of(*one) for _, *one in SYLLABLES} == set(GUIDE["finals"])


def test_a_trap_of_spelling_leads_to_pages_that_exist():
    for trap in GUIDE["spelling"]:
        assert all(id in GUIDE[f"{part}s"] for part, id in trap["about"]), trap


def test_every_word_is_read_as_the_library_reads_it():
    for text, word in GUIDE["words"].items():
        syllables = parse_phrase(text)
        assert " ".join(one.written for one in syllables) == word["pinyin"], text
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


def test_the_guide_offers_no_voice_that_was_rejected_for_the_word():
    first, second = (voice_named(id) for id in ("gemini-3.8-charon", "gemini-3.8-vindemiatrix"))
    assert first is VOICES[0]
    for text, one in GUIDE["words"].items():
        speaker = voice_named(one.get("voice", first.id))
        assert instead_of(text, speaker) is speaker, text
        other = second if speaker is first else first
        if instead_of(text, other) is not other:
            assert one.get("second") is False, text


def test_a_better_voice_exists_and_a_person_says_the_very_word():
    ids = {one.id for one in VOICES}
    for text, one in [*GUIDE["words"].items(), *((str(p["words"]), p) for p in GUIDE["pairs"])]:
        assert one.get("voice", VOICES[0].id) in ids, text
        if key := one.get("recording"):
            assert key in GUIDE["recordings"] and key == one["pinyin"], text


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
    found = {written: (initial, page_of(initial, final)) for written, initial, final in SYLLABLES}
    for part, id, one in SOUNDS:
        if "recording" not in one:
            assert id in ("o", "io", "ueng")  # there is none of these rare ones
            continue
        assert one["recording"] in GUIDE["recordings"]
        assert found[one["recording"][:-1]][part == "final"] == id, one["recording"]
    for tone, one in GUIDE["tones"].items():
        assert one["recording"] in GUIDE["recordings"] and one["recording"].endswith(tone)
