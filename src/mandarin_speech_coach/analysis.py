"""The one result that the command line, the server and the tests share."""

import json
from dataclasses import asdict, dataclass

from mandarin_speech_coach.difference import Pair
from mandarin_speech_coach.phrase import PhraseSyllable
from mandarin_speech_coach.pitch import Curve, Distance, Voice
from mandarin_speech_coach.shapes import Shape
from mandarin_speech_coach.tones import SpokenSyllable


@dataclass(frozen=True)
class Melody:
    """The pitch of one syllable. All curves are in semitones above the speaker's median."""

    said: Curve
    tone: int
    """The accepted tone that comes closest, or the usual one if there is no curve."""
    expected: Shape
    """What native speakers do with this tone between its neighbours."""
    distance: Distance | None


@dataclass(frozen=True)
class Pitch:
    """Of the whole recording, one value per frame."""

    times: tuple[float, ...]
    """In the original recording, in seconds."""
    hertz: tuple[float, ...]
    """As extracted. Means nothing where the confidence is low."""
    confidence: tuple[float, ...]
    semitones: tuple[float | None, ...]
    """Cleaned, above the speaker's median. None without a voice."""
    voice: Voice | None
    """None if there is no voice in the recording."""
    voice_known_before: bool
    """Whether it comes from earlier recordings. If not, a phrase of only high tones seems low."""


@dataclass(frozen=True)
class ExpectedSyllable(PhraseSyllable):
    """A syllable of a phrase that nobody has said yet."""

    expected: Shape
    """What native speakers do with its usual tone between its neighbours."""


@dataclass(frozen=True)
class TargetSyllable(PhraseSyllable):
    """A syllable of the phrase, and where it is in the original recording, in seconds."""

    start: float
    end: float
    confidence: float
    """How sure the model is, 0 to 1, that this very character was said at that moment."""
    melody: Melody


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
    pitch: Pitch
    duration: float
    model: Model

    def to_json(self, indent: int | None = None) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=indent)
