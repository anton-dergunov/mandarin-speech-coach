"""What is known about single recordings of the reference voices: which are rejected, which doubted.

``data/recordings.json`` is written by ``experiments/phrases/listen_task.py marks``. What it does not
name was heard right by the programs, or never checked. Neither proves that it is right.
"""

import json
from functools import cache
from importlib.resources import files
from typing import NamedTuple

from mandarin_speech_coach.reference import ReferenceVoice, tidy, voice_named


class _Known(NamedTuple):
    rejected: dict[str, dict[str, str]]
    """For a phrase the voices that must not say it, and who speaks instead."""
    doubted: dict[str, frozenset[str]]
    """For a voice the phrases."""


def instead_of(phrase: str, voice: ReferenceVoice) -> ReferenceVoice:
    """Who says the phrase if the voice's recording was rejected. Otherwise the voice itself."""
    better = _known().rejected.get(tidy(phrase), {}).get(voice.id)
    return voice_named(better) if better else voice


def doubted(phrase: str, voice: str) -> bool:
    """Whether a program did not hear the phrase in it, or the owner rejected it.

    A doubt stays when the owner accepted the recording: a beginner's ear is no proof.
    """
    phrase, known = tidy(phrase), _known()
    return phrase in known.doubted.get(voice, ()) or voice in known.rejected.get(phrase, {})


@cache
def _known() -> _Known:
    path = files("mandarin_speech_coach") / "data" / "recordings.json"
    found = json.loads(path.read_text("utf-8"))
    return _Known(
        found["rejected"],
        {voice: frozenset(phrases) for voice, phrases in found["doubted"].items()},
    )
