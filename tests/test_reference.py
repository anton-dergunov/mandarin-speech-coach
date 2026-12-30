import base64
import io
import logging
import wave

import httpx
import numpy as np
import pytest
from sounds import tone

from mandarin_speech_coach import audio, google_voices, kokoro_voices
from mandarin_speech_coach.errors import PhraseError, VoiceError
from mandarin_speech_coach.phrase import parse_phrase
from mandarin_speech_coach.reference import (
    FALLBACK,
    MOST_SYLLABLES,
    RATE,
    VOICES,
    References,
    reading,
    speak,
    voice_named,
)

GEMINI = voice_named("gemini-kore")
WAVENET = voice_named("wavenet-c")
SOUND = (tone(1, rate=RATE) * 32_767).astype(np.int16)


class Speaker:
    """Remembers what it was asked. Google's voices can be out of reach."""

    def __init__(self) -> None:
        self.asked: list[tuple[str, str]] = []
        self.google = True
        self.sound = SOUND

    def __call__(self, phrase, syllables, voice) -> np.ndarray:
        self.asked.append((voice.id, phrase))
        if voice.runs == "google" and not self.google:
            raise VoiceError("Google does not answer.")
        return self.sound


@pytest.fixture
def speaker():
    return Speaker()


@pytest.fixture
def references(tmp_path, speaker):
    return References(tmp_path / "references", speaker)


# ---------- what the voices are told ----------------------------------------------------------


@pytest.mark.parametrize(
    ("phrase", "said"),
    [
        ("你好", "ni2 hao3"),
        ("他一定不去", "ta1 yi2 ding4 bu2 qu4"),
        ("展览馆", "zhan2 lan2 guan3"),
        ("绿色", "lü4 se4"),
        ("谢谢", "xie4 xie5"),
    ],
)
def test_a_voice_is_told_the_tones_as_they_are_spoken(phrase, said):
    assert " ".join(reading(parse_phrase(phrase))) == said


def test_ssml_has_a_tag_for_each_word_and_keeps_the_pause():
    syllables = parse_phrase("你好，我很好")

    text = google_voices.ssml(syllables, reading(syllables))

    assert text.startswith('<speak><phoneme alphabet="pinyin" ph="ni2 hao3">你好</phoneme>，<')
    assert text.count("<phoneme") == len({one.word for one in syllables})


def test_only_a_told_voice_gets_pinyin_and_only_gemini_a_direction():
    syllables = parse_phrase("你好")
    ask = google_voices.request

    gemini = ask("你好", syllables, None, "Kore", "gemini-2.5-flash-tts")
    wavenet = ask("你好", syllables, ["ni2", "hao3"], "cmn-CN-Wavenet-C", "wavenet")

    assert gemini["input"] == {"text": "你好", "prompt": google_voices.PROMPT}
    assert gemini["voice"]["modelName"] == "gemini-2.5-flash-tts"
    assert list(wavenet["input"]) == ["ssml"]
    assert "modelName" not in wavenet["voice"]


def test_the_newest_gemini_gets_the_direction_apart_from_the_text(monkeypatch):
    sent = []
    wav = io.BytesIO()
    with wave.open(wav, "wb") as file:
        file.setparams((1, 2, RATE, 0, "NONE", ""))
        file.writeframes(SOUND.tobytes())
    data = {"inlineData": {"data": base64.b64encode(wav.getvalue()).decode()}}
    answers = [{"candidates": [{"content": {"parts": [data]}}]}, {"candidates": [{}]}]

    def post(url, headers, json, timeout):
        sent.append((url, json))
        return httpx.Response(200, json=answers.pop(0))

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(google_voices.login, "headers", lambda: {"x-goog-user-project": "ours"})
    given = ("你好", parse_phrase("你好"), None, "Kore", "gemini-3.8-flash-tts", "Slowly.")

    assert np.array_equal(google_voices.speak(*given), SOUND)
    url, body = sent[0]
    assert "/projects/ours/" in url and "gemini-3.8-flash-tts:" in url
    assert body["contents"][0]["parts"] == [
        {"text": "你好", "speechMetadata": {"style": "Slowly."}}
    ]
    with pytest.raises(VoiceError, match="without sound"):
        google_voices.speak(*given)


def test_kokoro_gets_signs_with_words_and_pauses():
    pytest.importorskip("misaki.zh_frontend")
    syllables = parse_phrase("你好，我吃四个")

    said = reading(syllables)
    signs = kokoro_voices.signs(syllables, said)

    before, after = signs.split(", ")
    assert before.count("/") == syllables[1].word - syllables[0].word
    assert after.count("/") == syllables[-1].word - syllables[2].word > 0
    assert [one for one in signs if one.isdigit()] == [one[-1] for one in said]


def test_the_three_sounds_written_i_have_three_signs():
    pytest.importorskip("misaki.zh_frontend")

    finals = {kokoro_voices._sign(one)[1:-1] for one in ("ji1", "zi1", "zhi1")}

    assert len(finals) == 3


# ---------- the store -------------------------------------------------------------------------


def test_a_phrase_is_made_once(references, speaker):
    first = references.get("你好", GEMINI)

    assert references.get("你 好。", GEMINI) == first
    assert references.find(first.id) == first
    assert len(speaker.asked) == 1
    assert audio.load(references.sound(first)).duration == pytest.approx(1, abs=0.03)


def test_another_voice_or_a_question_is_another_recording(references, speaker):
    made = {
        references.get("你好", GEMINI).id,
        references.get("你好", WAVENET).id,
        references.get("你好？", GEMINI).id,
    }

    assert len(made) == 3


@pytest.mark.parametrize(
    ("voice", "id"),
    [
        ("gemini-charon", "784759c56ab39065c04ae267"),
        ("gemini-kore", "cb989bcbb247d78234b46bd1"),
        ("wavenet-c", "1c518667620a6c65ccb01d9f"),
    ],
)
def test_what_was_paid_for_is_still_found(references, voice, id):
    assert references.get("你好", voice_named(voice)).id == id


def test_a_slow_recording_is_another_one_with_its_own_direction(references, monkeypatch):
    slow = voice_named("gemini-3.8-charon-slow")
    asked = []
    monkeypatch.setattr(google_voices, "speak", lambda *given: asked.append(given[-1]))

    speak("你好", parse_phrase("你好"), slow)
    speak("你好", parse_phrase("你好"), voice_named("gemini-3.8-charon"))

    assert asked == [google_voices.SLOW_PROMPT, google_voices.PROMPT]
    assert references.get("你好", slow).voice == slow.id
    assert (
        references.get("你好", slow).id
        != references.get("你好", voice_named("gemini-3.8-charon")).id
    )


def test_a_slow_word_may_be_said_twice(references, speaker):
    speaker.sound = np.tile(SOUND, 5)  # 水果 took Kore 5.05 seconds

    assert (
        references.get("水果", voice_named("gemini-3.8-charon-slow")).voice
        == "gemini-3.8-charon-slow"
    )
    with pytest.raises(VoiceError):  # the local voice, which is asked next, says no more
        references.get("水果", GEMINI)


def test_new_tones_are_said_anew_only_by_a_voice_that_is_told_them(references, monkeypatch):
    before = {one: references.get("你好", one).id for one in (GEMINI, WAVENET)}

    monkeypatch.setattr(
        "mandarin_speech_coach.reference.parse_phrase", lambda text: parse_phrase(text, "33")
    )

    assert references.get("你好", WAVENET).id != before[WAVENET]
    assert references.get("你好", GEMINI).id == before[GEMINI]  # it cost money


def test_without_google_the_local_voice_speaks_and_google_is_asked_again(
    references, speaker, caplog
):
    speaker.google = False
    with caplog.at_level(logging.WARNING):
        assert references.get("你好", GEMINI).voice == FALLBACK.id
    assert "Google does not answer" in caplog.text
    assert "你好" not in caplog.text

    speaker.google = True
    assert references.get("你好", GEMINI).voice == GEMINI.id


def test_a_stored_google_recording_plays_without_google(references, speaker):
    stored = references.get("你好", GEMINI)
    speaker.google = False

    assert references.get("你好", GEMINI) == stored
    assert len(speaker.asked) == 1


def test_a_local_choice_never_asks_google(references, speaker):
    def broken(phrase, syllables, voice):
        speaker.asked.append((voice.id, phrase))
        raise VoiceError("broken")

    references._speak = broken
    with pytest.raises(VoiceError):
        references.get("你好", FALLBACK)

    assert {voice for voice, _ in speaker.asked} == {FALLBACK.id}


@pytest.mark.parametrize(
    "sound",
    [
        pytest.param(np.zeros(RATE, np.int16), id="silence"),
        pytest.param(SOUND[: RATE // 4], id="cut off, as Gemini once did with 下"),
        pytest.param(np.tile(SOUND, 5), id="a whole sentence, as Gemini once made of 老师"),
    ],
)
def test_what_cannot_be_the_phrase_is_not_kept(references, speaker, sound):
    speaker.sound = sound

    with pytest.raises(VoiceError):
        references.get("你好", FALLBACK)

    speaker.sound = SOUND
    assert references.get("你好", FALLBACK).voice == FALLBACK.id


def test_a_recording_that_was_not_finished_does_not_count(references, speaker):
    made = references.get("你好", GEMINI)
    (references.sound(made).parent / f"{made.id}.json").unlink()

    assert references.find(made.id) is None
    assert references.get("你好", GEMINI) == made
    assert len(speaker.asked) == 2


def test_a_very_long_phrase_is_refused(references, speaker):
    with pytest.raises(PhraseError):
        references.get("好" * (MOST_SYLLABLES + 1), GEMINI)

    assert not speaker.asked


def test_the_ids_of_voices_are_different():
    assert len({one.id for one in VOICES}) == len(VOICES)


# ---------- Google ----------------------------------------------------------------------------

ACCOUNT, PROJECT = "learner@example.com", "the-project"


@pytest.fixture
def google(monkeypatch, tmp_path):
    """Google as it is seen from here: every request is kept, and answered."""
    credentials = pytest.importorskip("google.oauth2.credentials")
    file = tmp_path / "login.json"
    file.write_text("{}")
    for name in ("GOOGLE_CLOUD_PROJECT", "CLOUDSDK_CORE_PROJECT", "CLOUDSDK_CORE_ACCOUNT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SPEECH_COACH_GOOGLE_ACCOUNT", ACCOUNT)
    monkeypatch.setenv("SPEECH_COACH_GOOGLE_PROJECT", PROJECT)
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(file))
    monkeypatch.setattr(google_voices, "login", google_voices.GoogleLogin())
    monkeypatch.setattr("time.sleep", lambda seconds: None)

    class Google:
        account, project = ACCOUNT, PROJECT
        answers = [200]

        def __init__(self) -> None:
            self.spoken: list[httpx.Request] = []

        def load(self, path):
            assert path == str(file)
            return credentials.Credentials("token", quota_project_id=self.project), None

        def post(self, url, **given):
            sent = httpx.Request("POST", url, headers=given.get("headers"))
            if "tokeninfo" in url:
                return httpx.Response(200, json={"email": self.account}, request=sent)
            self.spoken.append(sent)
            status = self.answers[min(len(self.spoken), len(self.answers)) - 1]
            if status != 200:
                return httpx.Response(status, json={"error": {"message": "no"}}, request=sent)
            content = {"audioContent": base64.b64encode(wav(SOUND)).decode()}
            return httpx.Response(200, json=content, request=sent)

    google = Google()
    monkeypatch.setattr("google.auth.load_credentials_from_file", google.load)
    monkeypatch.setattr(httpx, "post", google.post)
    return google


def wav(samples: np.ndarray) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(RATE)
        output.writeframes(samples.tobytes())
    return file.getvalue()


def ask():
    return speak("你好", parse_phrase("你好"), GEMINI)


def test_a_google_voice_speaks_and_the_named_project_pays(google):
    assert np.array_equal(ask(), SOUND)
    assert google.spoken[0].headers["x-goog-user-project"] == PROJECT


@pytest.mark.parametrize("part", ["account", "project"])
def test_a_login_of_somebody_else_sends_nothing(google, part):
    setattr(google, part, "another")

    for _ in range(2):  # and it is not taken for checked the second time
        with pytest.raises(VoiceError, match="not asked"):
            ask()
    assert not google.spoken


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("GOOGLE_APPLICATION_CREDENTIALS", None),  # never the login that happens to be there
        ("GOOGLE_APPLICATION_CREDENTIALS", "/no/such/file"),
        ("SPEECH_COACH_GOOGLE_ACCOUNT", None),
        ("SPEECH_COACH_GOOGLE_PROJECT", None),
        ("GOOGLE_CLOUD_PROJECT", "another"),
        ("CLOUDSDK_CORE_ACCOUNT", "another"),
    ],
)
def test_without_a_clear_login_nothing_is_sent(google, monkeypatch, name, value):
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)

    with pytest.raises(VoiceError, match=name):
        ask()
    assert not google.spoken


@pytest.mark.parametrize(("answers", "asked"), [([503, 200], 2), ([429, 429], 2), ([403], 1)])
def test_a_passing_refusal_is_tried_once_more(google, answers, asked):
    google.answers = answers

    if answers[-1] == 200:
        ask()
    else:
        with pytest.raises(VoiceError, match=str(answers[-1])):
            ask()
    assert len(google.spoken) == asked
