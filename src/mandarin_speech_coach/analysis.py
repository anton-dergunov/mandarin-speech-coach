"""The one result that the command line, the server and the tests share."""

import json
from dataclasses import asdict, dataclass

from mandarin_speech_coach.difference import Pair
from mandarin_speech_coach.phrase import PhraseSyllable
from mandarin_speech_coach.tones import SpokenSyllable


@dataclass(frozen=True)
class TargetSyllable(PhraseSyllable):
    """A syllable of the phrase, and where it is in the original recording, in seconds."""

    start: float
    end: float
    confidence: float
    """How sure the model is, 0 to 1, that this very character was said at that moment."""


@dataclass(frozen=True)
class Model:
    name: str
    revision: str


@dataclass(frozen=True)
class Analysis:
    phrase: str
    target: tuple[TargetSyllable, ...]
    heard: tuple[SpokenSyllable, ...]
    pairs: tuple[Pair, ...]
    duration: float
    model: Model

    def to_json(self, indent: int | None = None) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=indent)
