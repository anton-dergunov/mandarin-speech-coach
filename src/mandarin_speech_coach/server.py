"""The practice page's way to the library: `speech-coach serve`. It holds no analysis logic."""

import asyncio
import traceback
from collections import deque
from collections.abc import AsyncIterator, Callable, Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from mandarin_speech_coach import acoustic, pitch, recordings
from mandarin_speech_coach.acoustic import AcousticModel
from mandarin_speech_coach.analysis import Analysis
from mandarin_speech_coach.audio import SAMPLE_RATE
from mandarin_speech_coach.errors import SpeechCoachError, VoiceError
from mandarin_speech_coach.pipeline import analyze, describe
from mandarin_speech_coach.reference import (
    VOICES,
    Reference,
    References,
    slow_of,
    speaks_new_phrases,
    voice_named,
)

WEB = Path("web/dist")
"""The built page, seen from the folder of the project."""
REFERENCES = Path("data/references")
"""The phrases spoken by a reference voice, seen from the same folder."""
MAX_BYTES = 10_000_000
"""Half a minute of uncompressed sound takes 6 MB."""
ATTEMPTS_FOR_VOICE = 4
"""So many earlier attempts are needed before their voice is trusted more than that of the new one.

A guess: the median of a single short phrase is off by 2.5 semitones for one in ten.
"""
ATTEMPTS_REMEMBERED = 200
_FOR_EVER = {"Cache-Control": "max-age=31536000, immutable"}
"""Another sound gets another id."""

_NOT_BUILT = """<!doctype html><title>Mandarin Speech Coach</title>
<p>The page is not built yet, or the server was started in another folder. In the project's folder:
<pre>npm --prefix web ci
npm --prefix web run build</pre>"""


class Coach:
    """One model, one learner, one analysis at a time. No recording of theirs is stored on disk."""

    def __init__(self, load: Callable[[], AcousticModel]) -> None:
        # With a single worker everything waits its turn, and the model is loaded first.
        self._worker = ThreadPoolExecutor(1)
        self._tracks: deque[pitch.Track] = deque(maxlen=ATTEMPTS_REMEMBERED)
        self._model: Future[AcousticModel] = self._worker.submit(_warm, load)
        self._model.add_done_callback(_report)

    @property
    def state(self) -> str:
        if not self._model.done():
            return "loading"
        return "failed" if self._model.exception() else "ready"

    def analyze(self, recording: bytes, phrase: str) -> "Future[Analysis]":
        return self._worker.submit(self._analyze, recording, phrase)

    def analyze_reference(
        self, recording: bytes, phrase: str, voice: pitch.Voice
    ) -> "Future[Analysis]":
        """It says nothing about the learner's voice."""
        return self._worker.submit(
            lambda: analyze(recording, phrase, self._model.result(), voice=voice)
        )

    def wake(self) -> None:
        """After some idle seconds a pass takes up to a second longer: let that pass be this one."""
        if self.state == "ready":
            self._worker.submit(_pass_noise, self._model.result())

    def close(self) -> None:
        self._worker.shutdown(cancel_futures=True)

    def _analyze(self, recording: bytes, phrase: str) -> Analysis:
        voice = None
        if len(self._tracks) >= ATTEMPTS_FOR_VOICE:
            voice = pitch.measure_voice(self._tracks)
        analysis = analyze(recording, phrase, self._model.result(), voice=voice)
        if analysis.heard:  # otherwise it may be anything but the speaker
            found = analysis.pitch
            self._tracks.append(
                pitch.Track(*map(np.array, (found.times, found.hertz, found.confidence)))
            )
        return analysis


def _warm(load: Callable[[], AcousticModel]) -> AcousticModel:
    """The first pass takes a second longer than all others, so it is not left to the learner."""
    model = load()
    _pass_noise(model)
    return model


def _pass_noise(model: AcousticModel) -> None:
    noise = np.random.default_rng(0).normal(0, 0.01, 3 * SAMPLE_RATE).astype(np.float32)
    model.log_probabilities(noise)
    pitch.extract(noise)


def _report(model: Future[AcousticModel]) -> None:
    if not model.cancelled() and (error := model.exception()):
        traceback.print_exception(error)


class WantedReference(BaseModel):
    phrase: str
    voice: str = VOICES[0].id
    exact: bool = False
    """This voice and no other, also for a phrase that it says badly. Two words that are compared need
    one voice."""
    slow: bool = False
    """The voice's slow recording, where there is one."""


async def _finished(coach: Coach, analysis: "Future[Analysis]") -> dict[str, Any]:
    try:
        return asdict(await asyncio.wrap_future(analysis))
    except Exception as error:
        if coach.state != "failed":
            raise
        raise HTTPException(
            503, "The speech model could not be loaded. The server's window says why."
        ) from error


def create_app(
    load: Callable[[], AcousticModel] = acoustic.baseline,
    vocabulary: Callable[[], Mapping[str, int]] = acoustic.vocabulary,
    web: Path = WEB,
    references: References | None = None,
) -> FastAPI:
    kept = references or References(REFERENCES)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.coach = Coach(load)
        # Its own worker: a voice may take seconds, and an analysis should not wait for it.
        app.state.speaking = ThreadPoolExecutor(1)
        yield
        app.state.speaking.shutdown(cancel_futures=True)
        app.state.coach.close()

    app = FastAPI(title="Mandarin Speech Coach", lifespan=lifespan)

    @app.exception_handler(SpeechCoachError)
    async def explain(_: Request, error: SpeechCoachError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, 503 if isinstance(error, VoiceError) else 422)

    @app.get("/api/health")
    async def health(request: Request) -> dict[str, str]:
        return {"model": request.app.state.coach.state}

    @app.post("/api/wake", status_code=202)
    async def wake(request: Request) -> None:
        request.app.state.coach.wake()

    @app.get("/api/phrases")
    def phrases(text: str) -> list[dict[str, Any]]:
        return [asdict(one) for one in describe(text, vocabulary())]

    @app.post("/api/analyses")
    async def analyses(
        request: Request,
        recording: Annotated[UploadFile, File()],
        phrase: Annotated[str, Form()],
    ) -> dict[str, Any]:
        data = await recording.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "The recording is too large.")
        coach: Coach = request.app.state.coach
        return await _finished(coach, coach.analyze(data, phrase))

    @app.get("/api/voices")
    def voices() -> list[dict[str, Any]]:
        return [
            {
                "id": one.id,
                "name": one.name,
                "speaker": one.speaker,
                "runs": one.runs,
                "speaks_new_phrases": speaks_new_phrases(one),
            }
            for one in VOICES
        ]

    @app.post("/api/references")
    async def make_reference(request: Request, wanted: WantedReference) -> dict[str, Any]:
        voice = voice_named(wanted.voice)
        if not wanted.exact:
            voice = recordings.instead_of(wanted.phrase, voice)
        # Only what was recorded in advance, and so checked. Google is never asked for a slow one.
        if wanted.slow and (slow := slow_of(voice)) and kept.has(wanted.phrase, slow):
            voice = slow
        making = request.app.state.speaking.submit(kept.get, wanted.phrase, voice)
        found = await asyncio.wrap_future(making)
        return {
            "id": found.id,
            "voice": found.voice,
            "fallback": found.voice != voice.id,
            "doubted": recordings.doubted(found.phrase, found.voice),
        }

    def stored(id: str) -> Reference:
        if found := kept.find(id):
            return found
        raise HTTPException(404, "There is no such recording.")

    @app.get("/api/references/{id}/sound")
    def reference_sound(id: str) -> FileResponse:
        return FileResponse(kept.sound(stored(id)), media_type="audio/ogg", headers=_FOR_EVER)

    @app.get("/api/references/{id}/analysis")
    async def reference_analysis(request: Request, id: str) -> dict[str, Any]:
        found = stored(id)
        coach: Coach = request.app.state.coach
        sound = kept.sound(found).read_bytes()
        voice = voice_named(found.voice).pitch
        return await _finished(coach, coach.analyze_reference(sound, found.phrase, voice))

    if (web / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web, html=True))
    else:

        @app.get("/")
        async def not_built() -> HTMLResponse:
            return HTMLResponse(_NOT_BUILT, 503)

    return app


def serve(port: int) -> None:
    import uvicorn

    print(f"Open http://localhost:{port} in the browser. Ctrl+C stops the server.", flush=True)
    # No access log: the phrases would be in it.
    uvicorn.run(create_app(), host="127.0.0.1", port=port, log_level="warning")
