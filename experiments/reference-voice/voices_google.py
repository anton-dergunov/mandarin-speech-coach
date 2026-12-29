"""Speaks the phrases with Google's voices. Called by `reference_run.py`, or alone: see `--help`."""

import base64
import json
import os
import subprocess
import time
from collections.abc import Sequence
from functools import cache
from itertools import groupby
from typing import Any
from xml.sax.saxutils import escape

import httpx

URL = "https://texttospeech.googleapis.com/v1/text:synthesize"


@cache
def _headers() -> dict[str, str]:
    """The login is that of the gcloud configuration in CLOUDSDK_ACTIVE_CONFIG_NAME."""
    command = ["gcloud", "auth", "print-access-token"]
    token = subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()
    project = os.environ["SPEECH_COACH_GOOGLE_PROJECT"]
    return {"Authorization": f"Bearer {token}", "x-goog-user-project": project}


def parts(syllables: Sequence[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """The syllables between two breaks."""
    found: list[list[dict[str, Any]]] = [[]]
    for one in syllables:
        found[-1].append(one)
        if one["break_after"]:
            found.append([])
    return found


def ssml(syllables: Sequence[dict[str, Any]], said: Sequence[str]) -> str:
    """One tag for each word, so that the voice still knows what belongs together."""
    marked = zip(syllables, said, strict=True)
    text = ""
    for _, word in groupby(marked, key=lambda pair: pair[0]["word"]):
        pairs = list(word)
        characters = "".join(one["character"] for one, _ in pairs)
        pinyin = " ".join(reading for _, reading in pairs)
        text += f'<phoneme alphabet="pinyin" ph="{pinyin}">{escape(characters)}</phoneme>'
        if pairs[-1][0]["break_after"]:
            text += "，"
    return f"<speak>{text}</speak>"


def request(
    system: str,
    spec: dict[str, Any],
    voice: str,
    phrase: dict[str, Any],
    said: Sequence[str] | None,
) -> dict[str, Any]:
    chosen: dict[str, Any] = {"languageCode": "cmn-CN", "name": voice}
    given: dict[str, Any] = {"text": phrase["phrase"]}
    if system.startswith("gemini"):
        chosen["modelName"] = spec["model"]
        given["prompt"] = spec["prompt"]
    elif said and system == "wavenet":
        given = {"ssml": ssml(phrase["syllables"], said)}
    elif said:
        readings = iter(said)
        given["customPronunciations"] = {
            "pronunciations": [
                {
                    "phrase": "".join(one["character"] for one in part),
                    "phoneticEncoding": "PHONETIC_ENCODING_PINYIN",
                    "pronunciation": " ".join(next(readings) for _ in part),
                }
                for part in parts(phrase["syllables"])
            ]
        }
    return {
        "input": given,
        "voice": chosen,
        "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24_000},
    }


def speak(body: dict[str, Any]) -> bytes:
    """A WAV file."""
    for attempt in range(6):
        answer = httpx.post(URL, headers=_headers(), json=body, timeout=60)
        if answer.is_success:
            return base64.b64decode(answer.json()["audioContent"])
        detail = answer.json().get("error", {}).get("message", "")
        # A Gemini voice now and then refuses words that it says a moment later.
        passing = answer.status_code in (429, 500, 503) or "usage guidelines" in detail
        if not passing:
            raise RuntimeError(f"{answer.status_code}: {detail}\n{json.dumps(body['input'])}")
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"Google gives no answer: {detail}")
