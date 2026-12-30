"""What the app says about single recordings, and how the owner's answers become that."""

import json
from importlib.resources import files

import pytest
from listen_task import rejections

from mandarin_speech_coach.phrases import collection
from mandarin_speech_coach.recordings import doubted, instead_of
from mandarin_speech_coach.reference import tidy, voice_named

KORE, CHARON = voice_named("gemini-kore"), voice_named("gemini-charon")
NOTHING: dict[str, dict] = {"instead": {}, "unsure": {}, "settled": {}}


def answer(take=0, note=None, status="done", phrase="大学", voice=KORE.id):
    return {"phrase": phrase, "voice": voice, "take": take, "note": note, "status": status}


def test_a_rejected_recording_has_another_speaker():
    assert instead_of("大学", KORE) is CHARON
    assert instead_of("大学。", KORE) is CHARON
    assert instead_of("大学", CHARON) is CHARON
    assert instead_of("你好", KORE) is KORE


def test_a_doubt_stays_when_the_owner_accepted_the_recording():
    assert doubted("油", KORE.id)
    assert not doubted("大学", CHARON.id)


def test_every_replacement_exists_and_is_not_rejected_itself():
    path = files("mandarin_speech_coach") / "data" / "recordings.json"
    known = json.loads(path.read_text("utf-8"))
    texts = {one.text for one in collection()}
    for phrase, voices in known["rejected"].items():
        assert phrase in texts and phrase == tidy(phrase)
        for voice, better in voices.items():
            assert voice_named(voice) and voice_named(better) and better not in voices, phrase
    for voice, phrases in known["doubted"].items():
        assert voice_named(voice) and len(set(phrases)) == len(phrases)


def test_use_gemini_means_the_other_gemini_voice():
    answers = [
        answer(note="Use gemini"),
        answer(note="Use gemini", phrase="承诺", voice=CHARON.id),
        answer(take=1, phrase="今年"),
    ]

    assert rejections(answers, NOTHING) == {
        "大学": {KORE.id: CHARON.id},
        "承诺": {CHARON.id: KORE.id},
    }


@pytest.mark.parametrize(
    "unread",
    [
        answer(note="Use wavenet"),
        answer(),
        answer(take=1, note="The other one is wrong"),
        answer(take=None, note="Use gemini", status="flag"),
    ],
)
def test_no_note_is_overlooked(unread):
    with pytest.raises(ValueError, match="大学"):
        rejections([unread], NOTHING)

    decided = {**NOTHING, "instead": {"大学": {KORE.id: "wavenet-c"}}}
    assert rejections([unread], decided) == decided["instead"]


def test_two_rejected_voices_need_a_third():
    answers = [answer(note="Use gemini"), answer(note="Use gemini", voice=CHARON.id)]

    with pytest.raises(ValueError, match="rejected too"):
        rejections(answers, NOTHING)
