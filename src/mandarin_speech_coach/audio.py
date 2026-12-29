"""Recordings: from the bytes of a file to trimmed 16 kHz mono sound, all in memory."""

import io
from dataclasses import dataclass
from pathlib import Path

import av
import numpy as np

from mandarin_speech_coach.errors import AudioError

SAMPLE_RATE = 16_000
MAX_SECONDS = 30.0
"""The model's memory grows with the square of the length."""
MIN_SECONDS = 0.1

SILENT_PEAK_DB = -60.0
"""Below this, relative to full scale, the whole recording counts as silent."""
SILENCE_DB = -30.0
"""Below this, relative to the loudest moment, a moment counts as silent."""
KEPT_SECONDS = 0.1
"""Left at both ends when trimming, for quiet consonants and creaky endings."""
MIN_PAUSE_SECONDS = 0.15
"""Shorter silence belongs to speech: the closure before b, d, g, p, t, k."""

_OPUS_BITS = 64_000
"""In a second. To the ear 32,000 are enough, but the pitch needs more: at 51,000 one curve in ten
moved by over half a semitone. See "How they are stored" in experiments/reference-voice."""
_STEP = SAMPLE_RATE // 100
# Only plain containers. Others, such as playlists, could make the decoder open further files.
_FORMATS = "matroska,webm,mov,mp4,m4a,3gp,3g2,mj2,wav,mp3,ogg,flac,aac"

Stretch = tuple[float, float]


@dataclass(frozen=True)
class Recording:
    samples: np.ndarray
    """Trimmed, 16 kHz mono, float32."""
    offset: float
    """Where ``samples`` begin in the original recording, in seconds."""
    duration: float
    """Of the original recording, in seconds."""
    silences: tuple[Stretch, ...]
    """Pauses, and the silence left at both ends, in seconds from the start of ``samples``."""


def load(source: str | Path | bytes) -> Recording:
    """Read a recording in any format that browsers make (WebM, MP4), or WAV, MP3, Ogg, FLAC."""
    if isinstance(source, bytes):
        return trim(decode(source))
    path = Path(source)
    try:
        data = path.read_bytes()
    except OSError as error:
        raise AudioError(f"Cannot open {path}: {error.strerror}.") from error
    return trim(decode(data))


def decode(data: bytes) -> np.ndarray:
    if not data:
        raise AudioError("The recording is empty.")
    blocks: list[np.ndarray] = []
    length = 0
    try:
        with av.open(io.BytesIO(data), "r", options={"format_whitelist": _FORMATS}) as container:
            if not container.streams.audio:
                raise AudioError("The file has no sound track.")
            resampler = av.AudioResampler(format="fltp", rate=SAMPLE_RATE)
            for frame in (*container.decode(audio=0), None):
                for block in resampler.resample(frame):
                    blocks.append(block.to_ndarray().mean(axis=0))
                    length += blocks[-1].size
                if length > MAX_SECONDS * SAMPLE_RATE:
                    raise AudioError(f"The recording is longer than {MAX_SECONDS:.0f} seconds.")
    except av.error.FFmpegError as error:
        raise AudioError("The file is not a recording that can be read.") from error
    if not length:
        raise AudioError("The recording is empty.")
    return np.concatenate(blocks).astype(np.float32)


def encode(samples: np.ndarray, rate: int) -> bytes:
    """Mono sound of 16 bits as Ogg Opus, small enough to keep thousands of phrases."""
    target = io.BytesIO()
    with av.open(target, "w", format="ogg") as container:
        stream = container.add_stream("libopus", rate=rate, layout="mono")
        stream.cctx.bit_rate = _OPUS_BITS
        frame = av.AudioFrame.from_ndarray(
            samples.astype(np.int16)[None], format="s16", layout="mono"
        )
        frame.sample_rate = rate
        container.mux(stream.encode(frame))
        container.mux(stream.encode(None))
    return target.getvalue()


def trim(samples: np.ndarray, min_pause: float = MIN_PAUSE_SECONDS) -> Recording:
    duration = samples.size / SAMPLE_RATE
    if duration < MIN_SECONDS:
        raise AudioError("The recording is too short.")

    padded = np.pad(samples, (0, -samples.size % _STEP))
    loudness = np.sqrt(np.mean(padded.reshape(-1, _STEP) ** 2, axis=1))
    loudest = loudness.max()
    if loudest < _ratio(SILENT_PEAK_DB):
        raise AudioError("The recording is silent. Is the right microphone switched on?")

    audible = np.flatnonzero(loudness >= loudest * _ratio(SILENCE_DB))
    kept = round(KEPT_SECONDS * 100)
    first = max(audible[0] - kept, 0)
    last = min(audible[-1] + 1 + kept, loudness.size)
    trimmed = samples[first * _STEP : last * _STEP]
    seconds = trimmed.size / SAMPLE_RATE

    edges = [(0, audible[0]), *zip(audible[:-1] + 1, audible[1:], strict=True)]
    silences = [
        ((max(start, first) - first) / 100, (end - first) / 100)
        for start, end in edges
        if end > start and (start == 0 or end - start >= min_pause * 100)
    ]
    ending = (audible[-1] + 1 - first) / 100
    if ending < seconds:
        silences.append((ending, seconds))
    return Recording(trimmed, float(first / 100), duration, tuple(silences))


def _ratio(decibels: float) -> float:
    return float(10 ** (decibels / 20))
