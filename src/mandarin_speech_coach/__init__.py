"""Says how close a spoken Mandarin phrase was to the target, syllable by syllable."""

from mandarin_speech_coach.analysis import Analysis
from mandarin_speech_coach.errors import SpeechCoachError
from mandarin_speech_coach.pipeline import analyze

__all__ = ["Analysis", "SpeechCoachError", "analyze"]
