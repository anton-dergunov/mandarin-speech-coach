"""Phrases spoken well, to listen to and to compare with. Each is made once and then kept."""

import hashlib
import importlib.util
import json
import logging
import os
import re
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Literal

import numpy as np

from mandarin_speech_coach import audio, google_voices, kokoro_voices, pitch
from mandarin_speech_coach.errors import PhraseError, SpeechCoachError, VoiceError
from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase
from mandarin_speech_coach.tones import with_tone

RATE = 24_000
"""Of every voice here."""
MOST_SYLLABLES = 60
"""At the pace of the slowest voice this is about 20 seconds; an analysis takes up to 30."""
_QUIETEST = 0.01
_SHORTEST = 0.3
"""Seconds. One syllable takes 0.4 at least, with the silence around it."""
_LONGEST = (1.0, 1.5)
"""Seconds for a phrase and for each syllable, twice what the slowest take. Gemini once made a whole
sentence of 老师."""
_LONGEST_SLOW = (3.0, 2.0)
"""Room for a word said twice, as Gemini does when asked to be slow. That is a small fault, and the
recognizer finds it."""
_ID = re.compile(r"[0-9a-f]{24}")
_NOT_INSTALLED = "The voices are not installed. Install them with: uv sync --extra voice"

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReferenceVoice:
    id: str
    name: str
    speaker: Literal["woman", "man"]
    runs: Literal["local", "google"]
    """Google gets the text of the phrase. A local voice sends nothing."""
    model: str
    called: str
    """The model's own name for the voice."""
    told: bool
    """Whether it is told our pinyin. The others read the characters themselves."""
    pitch: pitch.Voice
    """Measured over 20 phrases or more, because one short phrase says little about a voice."""
    pace: float = 1.0
    slow: bool = False

    @property
    def prompt(self) -> str | None:
        """The direction, which only Gemini takes."""
        if not self.model.startswith("gemini"):
            return None
        return google_voices.SLOW_PROMPT if self.slow else google_voices.PROMPT


def _kokoro(
    id: str, name: str, speaker: Literal["woman", "man"], called: str, *hertz: float
) -> ReferenceVoice:
    model = f"{kokoro_voices.MODEL}@{kokoro_voices.REVISION}"
    return ReferenceVoice(id, name, speaker, "local", model, called, True, pitch.Voice(*hertz))


def _google(
    id: str,
    name: str,
    speaker: Literal["woman", "man"],
    model: str,
    called: str,
    *hertz: float,
) -> ReferenceVoice:
    # Told the pinyin, Chirp 3 says meaningless syllables before one phrase in five.
    told = model == "wavenet"
    return ReferenceVoice(id, name, speaker, "google", model, called, told, pitch.Voice(*hertz))


VOICES = (
    _google("gemini-3.8-charon", "Gemini 3.8 Charon", "man", "gemini-3.8-flash-tts", "Charon",
            120.5, 51.8, 248.6),
    _google("gemini-3.8-vindemiatrix", "Gemini 3.8 Vindemiatrix", "woman", "gemini-3.8-flash-tts",
            "Vindemiatrix", 187.1, 81.8, 369.7),
    _google("gemini-charon", "Gemini 3.1 Charon", "man", "gemini-3.1-flash-tts-preview", "Charon",
            119.8, 51.5, 280.0),
    _google("gemini-kore", "Gemini 2.5 Kore", "woman", "gemini-2.5-flash-tts", "Kore",
            184.8, 84.5, 379.3),
    _kokoro("kokoro-052", "Kokoro 52", "man", "zm_052", 142.7, 64.7, 273.1),
    _kokoro("kokoro-029", "Kokoro 29", "man", "zm_029", 104.9, 51.7, 173.4),
    _google("wavenet-c", "WaveNet C", "man", "wavenet", "cmn-CN-Wavenet-C", 118.6, 50.0, 249.9),
    _kokoro("kokoro-078", "Kokoro 78", "woman", "zf_078", 210.6, 98.9, 377.1),
    _google("wavenet-a", "WaveNet A", "woman", "wavenet", "cmn-CN-Wavenet-A", 198.5, 90.6, 366.4),
    _google("chirp-charon", "Chirp Charon", "man", "chirp3-hd", "cmn-CN-Chirp3-HD-Charon",
            114.6, 50.9, 212.2),
    _google("chirp-kore", "Chirp Kore", "woman", "chirp3-hd", "cmn-CN-Chirp3-HD-Kore",
            224.0, 99.3, 408.9),
)  # fmt: skip
"""The first is the default and the second its companion, both chosen by the owner (experiments/phrases).
The others as the owner heard them in experiments/reference-voice, the best first."""
FALLBACK = next(one for one in VOICES if one.runs == "local")
"""Speaks when Google does not."""


def _slowly(id: str, *hertz: float) -> ReferenceVoice:
    clear = next(one for one in VOICES if one.id == id)
    name = f"{clear.name}, slow"
    return replace(clear, id=f"{id}-slow", name=name, slow=True, pitch=pitch.Voice(*hertz))


SLOW_VOICES = (
    _slowly("gemini-3.8-charon", 115.4, 50.1, 249.3),
    _slowly("gemini-3.8-vindemiatrix", 182.8, 79.2, 367.6),
)
"""The same speakers asked to speak slowly, which moves their range. Not for the choice on the page:
only recordings made in advance have been checked."""


def slow_of(voice: ReferenceVoice) -> ReferenceVoice | None:
    """The same speaker asked to speak slowly, if there is one."""
    return next((one for one in SLOW_VOICES if one.id == f"{voice.id}-slow"), None)


Speak = Callable[[str, Sequence[PhraseSyllable], ReferenceVoice], np.ndarray]


@dataclass(frozen=True)
class Reference:
    """A stored recording."""

    id: str
    phrase: str
    voice: str
    """The id of the voice that really spoke."""


def voice_named(id: str) -> ReferenceVoice:
    for one in (*VOICES, *SLOW_VOICES):
        if one.id == id:
            return one
    raise SpeechCoachError(f"There is no voice “{id}”.")


def speaks_new_phrases(voice: ReferenceVoice) -> bool:
    """Whether it is set up on this computer. Google itself is not asked. What is stored always
    plays."""
    needed = "kokoro" if voice.runs == "local" else "google.auth"
    try:
        installed = importlib.util.find_spec(needed) is not None
    except ModuleNotFoundError:  # not even `google`
        installed = False
    return installed and (voice.runs == "local" or google_voices.login.problem() is None)


def speak(phrase: str, syllables: Sequence[PhraseSyllable], voice: ReferenceVoice) -> np.ndarray:
    """Sound of 16 bits at ``RATE``."""
    said = reading(syllables) if voice.told else None
    try:
        if voice.runs == "google":
            prompt = voice.prompt or google_voices.PROMPT
            return google_voices.speak(phrase, syllables, said, voice.called, voice.model, prompt)
        assert said is not None
        return kokoro_voices.speak(syllables, said, voice.called, voice.pace)
    except ImportError as error:
        raise VoiceError(_NOT_INSTALLED) from error


def reading(syllables: Sequence[PhraseSyllable]) -> list[str]:
    """The pinyin with the tones as they are spoken: `ni2 hao3`."""
    return [with_tone(one, one.spoken[0]) for one in syllables]


def impossible(samples: np.ndarray, syllables: int, slow: bool = False) -> str | None:
    """What is wrong with sound that cannot be the phrase, whoever listens."""
    seconds = samples.size / RATE
    if seconds < _SHORTEST or np.abs(samples / 32_768).max() < _QUIETEST:
        return "nothing"
    whole, each = _LONGEST_SLOW if slow else _LONGEST
    if seconds > whole + each * syllables:
        return "more than the phrase"
    return None


class References:
    """The recordings in one folder. Used by one thread at a time."""

    def __init__(self, folder: Path, speak: Speak = speak) -> None:
        self._folder = folder
        self._speak = speak

    def get(self, phrase: str, voice: ReferenceVoice) -> Reference:
        """Finds the recording or makes it. When Google cannot, a voice on this computer speaks."""
        phrase = tidy(phrase)
        syllables = parse_phrase(phrase)
        if len(syllables) > MOST_SYLLABLES:
            raise PhraseError(f"The phrase has more than {MOST_SYLLABLES} syllables.")
        try:
            return self._get(phrase, syllables, voice)
        except VoiceError as error:
            if voice.runs == "local":
                raise
            log.warning("%s The voice on this computer speaks instead.", error)
            # Stored as what it is, so that Google is asked again next time.
            return self._get(phrase, syllables, FALLBACK)

    def find(self, id: str) -> Reference | None:
        about = self._folder / f"{id}.json"
        if not _ID.fullmatch(id) or not about.is_file():
            return None
        return Reference(id, **json.loads(about.read_text("utf-8")))

    def has(self, phrase: str, voice: ReferenceVoice) -> bool:
        phrase = tidy(phrase)
        return self.find(_digest(phrase, parse_phrase(phrase), voice)) is not None

    def put(self, phrase: str, voice: ReferenceVoice, samples: np.ndarray) -> Reference:
        """Stores a recording that was made before, in place of any that is there."""
        phrase = tidy(phrase)
        syllables = parse_phrase(phrase)
        if wrong := impossible(samples, len(syllables), voice.slow):
            raise VoiceError(f"{voice.name} said {wrong}.")
        made = Reference(_digest(phrase, syllables, voice), phrase, voice.id)
        about = {part: value for part, value in asdict(made).items() if part != "id"}
        self._folder.mkdir(parents=True, exist_ok=True)
        self._write(f"{made.id}.ogg", audio.encode(samples, RATE))
        # The last one: a recording without it does not count.
        self._write(f"{made.id}.json", json.dumps(about, ensure_ascii=False).encode())
        return made

    def sound(self, reference: Reference) -> Path:
        """Ogg Opus."""
        return self._folder / f"{reference.id}.ogg"

    def _get(
        self, phrase: str, syllables: Sequence[PhraseSyllable], voice: ReferenceVoice
    ) -> Reference:
        id = _digest(phrase, syllables, voice)
        if found := self.find(id):
            return found
        return self.put(phrase, voice, self._speak(phrase, syllables, voice))

    def _write(self, name: str, content: bytes) -> None:
        unfinished = self._folder / f"{name}.part"
        unfinished.write_bytes(content)
        os.replace(unfinished, self._folder / name)


def tidy(phrase: str) -> str:
    """The same for 你好 and 你好。, but not for 你好？, which may sound different."""
    return re.sub(r"\s", "", unicodedata.normalize("NFC", phrase)).rstrip("。.，,、；;：:")


def _digest(phrase: str, syllables: Sequence[PhraseSyllable], voice: ReferenceVoice) -> str:
    """Of all that changes the sound, and nothing else.

    A voice that reads the characters itself never sees our tones. So a better rule for tones must
    not throw its recordings away, which cost money.
    """
    parts = {
        "phrase": phrase,
        "said": reading(syllables) if voice.told else None,
        "model": voice.model,
        "voice": voice.called,
        "pace": voice.pace,
        "prompt": voice.prompt,
    }
    text = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:24]
