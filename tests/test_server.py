import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from sounds import encode, silence, tone
from stored import CASES, StoredModel, recording, result
from test_stored import assert_close

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient

from mandarin_speech_coach import audio
from mandarin_speech_coach.errors import VoiceError
from mandarin_speech_coach.recordings import _Known
from mandarin_speech_coach.reference import (
    FALLBACK,
    RATE,
    VOICES,
    References,
    voice_named,
)
from mandarin_speech_coach.server import MAX_BYTES, create_app

PHRASE = "今天天气很好"


@pytest.fixture
def model():
    return StoredModel("weather")


@pytest.fixture
def client(model, tmp_path):
    with TestClient(create_app(lambda: model, lambda: model.vocabulary, tmp_path)) as client:
        yield client


def send(client, data: bytes | None = None, phrase: str = PHRASE):
    data = recording("as-expected").read_bytes() if data is None else data
    return client.post("/api/analyses", files={"recording": data}, data={"phrase": phrase})


def test_a_recording_in_and_the_stored_result_out(client):
    answer = send(client)

    assert answer.status_code == 200
    assert_close(answer.json(), result("as-expected"))


def test_a_phrase_is_described_before_it_is_said(client):
    answer = client.get("/api/phrases", params={"text": PHRASE}).json()

    assert [one["spoken"] for one in answer] == [[1], [1], [1], [4], [2], [3]]
    said = result("as-expected")["target"]
    assert [one["expected"] for one in answer] == [one["melody"]["expected"] for one in said]


@pytest.mark.parametrize(
    ("text", "part"), [("", "no Chinese"), ("hello", "Cannot read"), ("今天吃饭", "does not know")]
)
def test_a_phrase_that_cannot_be_used_is_explained(client, text, part):
    answer = client.get("/api/phrases", params={"text": text})

    assert answer.status_code == 422
    assert part in answer.json()["detail"]


@pytest.mark.parametrize(
    ("data", "part"),
    [
        (b"", "empty"),
        (b"no sound at all", "cannot be read|can be read"),
        (encode(silence(1), "wav", "pcm_s16le", 16_000), "silent"),
    ],
)
def test_a_recording_that_cannot_be_used_is_explained(client, data, part):
    answer = send(client, data)

    assert answer.status_code == 422
    assert any(one in answer.json()["detail"] for one in part.split("|"))
    assert send(client).status_code == 200  # and the next one works


def test_a_huge_upload_is_refused(client):
    assert send(client, bytes(MAX_BYTES + 1)).status_code == 413


def test_two_recordings_at_once_wait_for_each_other(client, model):
    busy = threading.Lock()
    answer = model.log_probabilities

    def alone(samples: np.ndarray) -> np.ndarray:
        assert busy.acquire(blocking=False), "two analyses at once"
        try:
            threading.Event().wait(0.05)
            return answer(samples)
        finally:
            busy.release()

    model.log_probabilities = alone
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda _: send(client), range(4)))
    assert [one.status_code for one in answers] == [200] * 4


def test_a_recording_waits_while_the_model_loads(model, tmp_path):
    go = threading.Event()

    def load() -> StoredModel:
        go.wait(10)
        return model

    with TestClient(create_app(load, lambda: model.vocabulary, tmp_path)) as client:
        assert client.get("/api/health").json() == {"model": "loading"}
        with ThreadPoolExecutor(1) as pool:
            waiting = pool.submit(send, client)
            assert client.get("/api/health").json() == {"model": "loading"}
            assert not waiting.done()
            go.set()
            assert waiting.result(10).status_code == 200
        assert client.get("/api/health").json() == {"model": "ready"}


def test_a_model_that_cannot_be_loaded_is_reported(model, tmp_path, capsys):
    go = threading.Event()

    def load() -> StoredModel:
        go.wait(10)
        raise OSError("no network")

    with TestClient(create_app(load, lambda: model.vocabulary, tmp_path)) as client:
        with ThreadPoolExecutor(1) as pool:
            waiting = pool.submit(send, client)
            go.set()
            assert waiting.result(10).status_code == 503
        assert client.get("/api/health").json() == {"model": "failed"}
        assert send(client).status_code == 503
    assert "no network" in capsys.readouterr().err


def test_the_model_can_be_woken_before_the_recording_comes(client, model):
    send(client)
    passes = []
    answer = model.log_probabilities

    def counted(samples: np.ndarray) -> np.ndarray:
        passes.append(samples.size)
        return answer(samples)

    model.log_probabilities = counted

    assert client.post("/api/wake").status_code == 202
    assert send(client).status_code == 200

    assert len(passes) == 2


def test_the_voice_of_four_attempts_is_used_for_the_fifth(client):
    known = [send(client).json()["pitch"]["voice_known_before"] for _ in range(5)]

    assert known == [False] * 4 + [True]


def test_attempts_in_which_nothing_was_heard_say_nothing_about_the_voice(tmp_path):
    model = StoredModel(CASES["nothing-heard"].sample, silent=True)
    with TestClient(create_app(lambda: model, lambda: model.vocabulary, tmp_path)) as client:
        assert not any(send(client).json()["pitch"]["voice_known_before"] for _ in range(6))


def test_the_page_is_served_or_says_how_to_build_it(client, model, tmp_path):
    assert "npm" in client.get("/").text

    (tmp_path / "index.html").write_text("the page")
    with TestClient(create_app(lambda: model, lambda: model.vocabulary, tmp_path)) as built:
        assert built.get("/").text == "the page"
        assert built.get("/api/health").status_code == 200


# ---------- reference voices ------------------------------------------------------------------


def weather(phrase, syllables, voice) -> np.ndarray:
    """The stored sample, for which the stored model knows the answer. Without Google."""
    if voice.runs == "google":
        raise VoiceError("Google does not answer.")
    samples = audio.decode(recording("as-expected").read_bytes())
    return (np.repeat(samples, 3)[::2] * 32_767).astype(np.int16)  # 16 to 24 kHz


@pytest.fixture
def speaking(model, tmp_path):
    kept = References(tmp_path / "references", weather)
    app = create_app(lambda: model, lambda: model.vocabulary, tmp_path, kept)
    with TestClient(app) as client:
        yield client


def test_a_reference_is_made_and_played(speaking):
    made = speaking.post("/api/references", json={"phrase": PHRASE, "voice": FALLBACK.id})

    about = {"voice": FALLBACK.id, "fallback": False, "doubted": False}
    assert made.json() == {"id": made.json()["id"], **about}
    sound = speaking.get(f"/api/references/{made.json()['id']}/sound")
    assert sound.headers["content-type"] == "audio/ogg"
    assert sound.content[:4] == b"OggS"


def test_the_answer_says_that_another_voice_spoke(speaking):
    made = speaking.post("/api/references", json={"phrase": PHRASE}).json()

    assert (made["voice"], made["fallback"]) == (FALLBACK.id, True)


@pytest.fixture
def rejecting(monkeypatch):
    """Kokoro's 029 must not say the phrase, and 052, which says it instead, is doubted."""
    known = _Known({PHRASE: {"kokoro-029": "kokoro-052"}}, {"kokoro-052": frozenset({PHRASE})})
    monkeypatch.setattr("mandarin_speech_coach.recordings._known", lambda: known)


@pytest.mark.parametrize("phrase", [PHRASE, f"{PHRASE}。"])
def test_a_rejected_recording_is_replaced_and_a_doubted_one_says_so(speaking, rejecting, phrase):
    wanted = {"phrase": phrase, "voice": "kokoro-029"}
    made = speaking.post("/api/references", json=wanted).json()

    # Not a fallback: Google has not failed.
    assert (made["voice"], made["fallback"], made["doubted"]) == ("kokoro-052", False, True)


def test_a_comparison_gets_the_very_voice_that_it_asks_for(speaking, rejecting):
    wanted = {"phrase": PHRASE, "voice": "kokoro-029", "exact": True}
    made = speaking.post("/api/references", json=wanted).json()

    assert (made["voice"], made["fallback"], made["doubted"]) == ("kokoro-029", False, True)


def test_a_reference_is_analysed_with_its_own_voice_and_not_taken_for_the_learner(speaking):
    id = speaking.post("/api/references", json={"phrase": PHRASE}).json()["id"]

    for _ in range(5):
        analysis = speaking.get(f"/api/references/{id}/analysis").json()

    assert analysis["phrase"] == PHRASE
    assert analysis["pitch"]["voice"]["median"] == FALLBACK.pitch.median
    assert not send(speaking).json()["pitch"]["voice_known_before"]


def test_a_reference_plays_while_the_model_loads(model, tmp_path):
    go = threading.Event()

    def load() -> StoredModel:
        go.wait(10)
        return model

    kept = References(tmp_path / "references", weather)
    app = create_app(load, lambda: model.vocabulary, tmp_path, kept)
    with TestClient(app) as client:
        id = client.post("/api/references", json={"phrase": PHRASE}).json()["id"]
        assert client.get(f"/api/references/{id}/sound").status_code == 200
        assert client.get("/api/health").json() == {"model": "loading"}
        go.set()


@pytest.mark.parametrize("id", ["0" * 24, "x", "..%2F..%2Fsecret", "%2e%2e"])
@pytest.mark.parametrize("part", ["sound", "analysis"])
def test_an_unknown_recording_is_not_found(speaking, tmp_path, id, part):
    (tmp_path / "secret.json").write_text("{}")

    assert speaking.get(f"/api/references/{id}/{part}").status_code == 404


def test_what_cannot_be_spoken_is_explained(speaking, model, tmp_path):
    def broken(phrase, syllables, voice):
        raise VoiceError("The voices are not installed.")

    for wanted in ({"phrase": "hello"}, {"phrase": PHRASE, "voice": "nobody"}):
        assert speaking.post("/api/references", json=wanted).status_code == 422
    app = create_app(
        lambda: model, lambda: model.vocabulary, tmp_path, References(tmp_path / "none", broken)
    )
    with TestClient(app) as client:
        answer = client.post("/api/references", json={"phrase": PHRASE})
    assert (answer.status_code, answer.json()["detail"]) == (503, "The voices are not installed.")


def test_the_voices_are_listed_best_first(speaking, monkeypatch):
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)

    listed = speaking.get("/api/voices").json()

    assert [one["id"] for one in listed] == [one.id for one in VOICES]
    assert not any(one["speaks_new_phrases"] for one in listed if one["runs"] == "google")


def test_a_slow_recording_plays_where_there_is_one_and_google_is_not_asked(model, tmp_path):
    asked = []

    def speak(phrase, syllables, voice):
        asked.append(voice.id)
        return (tone(1, rate=RATE) * 32_767).astype(np.int16)

    references = References(tmp_path, speak)
    clear = voice_named("gemini-3.8-charon")
    wanted = {"phrase": PHRASE, "voice": clear.id, "slow": True}
    with TestClient(create_app(lambda: model, references=references)) as client:
        assert client.post("/api/references", json=wanted).json()["voice"] == clear.id

        references.get(PHRASE, voice_named(f"{clear.id}-slow"))
        made = client.post("/api/references", json=wanted).json()

    assert (made["voice"], made["fallback"]) == (f"{clear.id}-slow", False)
    assert asked == [clear.id, f"{clear.id}-slow"]
