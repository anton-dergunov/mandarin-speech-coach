import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from sounds import encode, silence
from stored import CASES, StoredModel, recording, result
from test_stored import assert_close

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient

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
