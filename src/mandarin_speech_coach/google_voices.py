"""Speaks with the voices of Google Cloud. Only the text of a phrase is sent, never a recording."""

import base64
import io
import time
import wave
from collections.abc import Sequence
from itertools import groupby
from typing import Any
from xml.sax.saxutils import escape

import numpy as np

from mandarin_speech_coach.errors import VoiceError
from mandarin_speech_coach.google_login import GoogleLogin
from mandarin_speech_coach.phrase import PhraseSyllable

URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
AGENT_URL = (
    "https://aiplatform.googleapis.com/v1/projects/{project}/locations/global"
    "/publishers/google/models/{model}:generateContent"
)
"""For Gemini 3.8, which the address above does not know."""
AGENT_MODELS = "gemini-3.8"
RATE = 24_000
PROMPT = (
    "Say this in standard Mandarin Chinese, clearly and naturally, "
    "as a teacher who gives a learner an example."
)
"""For the Gemini voices. They were chosen with these words, and others may sound different. The store
finds recordings by it, so another direction needs a name of its own."""
SLOW_PROMPT = (
    "Say this in standard Mandarin Chinese, clearly and naturally, a little more slowly than usual, "
    "as a teacher who gives a learner an example."
)
"""Chosen by the owner in experiments/slow-speech, where it is called `gentle`."""

login = GoogleLogin()


def speak(
    phrase: str,
    syllables: Sequence[PhraseSyllable],
    said: Sequence[str] | None,
    name: str,
    model: str,
    prompt: str = PROMPT,
) -> np.ndarray:
    """Sound of 16 bits at ``RATE``. Without ``said`` the voice reads the characters itself."""
    import httpx

    agent = model.startswith(AGENT_MODELS)
    if agent:
        body = agent_request(phrase, name, prompt)
    else:
        body = request(phrase, syllables, said, name, model, prompt)
    for last in (False, True):
        try:
            headers = login.headers()
            project = headers["x-goog-user-project"]
            url = AGENT_URL.format(project=project, model=model) if agent else URL
            answer = httpx.post(url, headers=headers, json=body, timeout=30)
        except httpx.HTTPError as error:
            raise VoiceError("Google does not answer.") from error
        if answer.is_success:
            found = answer.json()
            return _samples(
                base64.b64decode(_agent_sound(found) if agent else found["audioContent"])
            )
        detail = _detail(answer)
        # A Gemini voice now and then refuses words that it says a moment later.
        passing = answer.status_code in (429, 500, 503) or "usage guidelines" in detail
        if last or not passing:
            break
        time.sleep(1)
    raise VoiceError(f"Google refuses ({answer.status_code}): {detail}", answer.status_code)


def request(
    phrase: str,
    syllables: Sequence[PhraseSyllable],
    said: Sequence[str] | None,
    name: str,
    model: str,
    prompt: str = PROMPT,
) -> dict[str, Any]:
    voice = {"languageCode": "cmn-CN", "name": name}
    given = {"text": phrase} if said is None else {"ssml": ssml(syllables, said)}
    if model.startswith("gemini"):
        voice["modelName"] = model
        given["prompt"] = prompt
    # The uncompressed original: Google's own MP3 is audibly worse, and costs the same.
    sound = {"audioEncoding": "LINEAR16", "sampleRateHertz": RATE}
    return {"input": given, "voice": voice, "audioConfig": sound}


def agent_request(phrase: str, name: str, prompt: str) -> dict[str, Any]:
    """The direction has a field of its own, so that it is not read aloud."""
    part = {"text": phrase, "speechMetadata": {"style": prompt}}
    voice = {"voiceConfig": {"voice": name}}
    return {
        "contents": [{"role": "user", "parts": [part]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": voice},
    }


def _agent_sound(answer: dict[str, Any]) -> str:
    try:
        return str(answer["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    except (KeyError, IndexError) as error:
        # As if it had refused the phrase: asking again at once would give the same.
        raise VoiceError("Google answers without sound.", 400) from error


def ssml(syllables: Sequence[PhraseSyllable], said: Sequence[str]) -> str:
    """One tag for each word, so that the voice still knows what belongs together."""
    text = ""
    for _, word in groupby(zip(syllables, said, strict=True), key=lambda pair: pair[0].word):
        pairs = list(word)
        characters = escape("".join(one.character for one, _ in pairs))
        pinyin = " ".join(reading for _, reading in pairs)
        text += f'<phoneme alphabet="pinyin" ph="{pinyin}">{characters}</phoneme>'
        if pairs[-1][0].break_after:
            text += "，"
    return f"<speak>{text}</speak>"


def _samples(wav: bytes) -> np.ndarray:
    with wave.open(io.BytesIO(wav)) as file:
        return np.frombuffer(file.readframes(file.getnframes()), "<i2")


def _detail(answer: Any) -> str:
    try:
        return str(answer.json()["error"]["message"])
    except (ValueError, KeyError, TypeError):
        return "no reason given"
