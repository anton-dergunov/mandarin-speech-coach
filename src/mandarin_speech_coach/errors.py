"""Problems that the person using the library can understand and act on."""


class SpeechCoachError(Exception):
    """Base of all errors whose message is meant to be shown."""


class AudioError(SpeechCoachError):
    """The recording cannot be used."""


class PhraseError(SpeechCoachError):
    """The target phrase cannot be used."""


class AlignmentError(SpeechCoachError):
    """The recording and the phrase cannot be lined up."""


class VoiceError(SpeechCoachError):
    """A reference voice cannot speak."""
