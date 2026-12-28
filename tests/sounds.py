"""Artificial sound, and log-probabilities with known answers."""

import io
from collections.abc import Sequence

import av
import numpy as np


def tone(seconds: float, level: float = 0.3, rate: int = 16_000) -> np.ndarray:
    times = np.arange(round(seconds * rate)) / rate
    return (level * np.sin(2 * np.pi * 220 * times)).astype(np.float32)


def silence(seconds: float, rate: int = 16_000) -> np.ndarray:
    return np.zeros(round(seconds * rate), dtype=np.float32)


def encode(samples: np.ndarray, container: str, codec: str, rate: int, channels: int = 1) -> bytes:
    """A file as a browser or a recorder would write it."""
    layout = {1: "mono", 2: "stereo"}[channels]
    file = io.BytesIO()
    with av.open(file, "w", format=container) as output:
        stream = output.add_stream(codec, rate=rate, layout=layout)
        assert isinstance(stream, av.AudioStream)
        if samples.size:
            frame = av.AudioFrame.from_ndarray(
                np.repeat(samples, channels)[None].astype(np.float32), format="flt", layout=layout
            )
            frame.sample_rate = rate
            output.mux(stream.encode(frame))
        output.mux(stream.encode(None))
    return file.getvalue()


def spoken(frames: Sequence[int], tokens: int, sure: float = 0.9) -> np.ndarray:
    """Log-probabilities of a model that hears the given token in each frame."""
    probabilities = np.full((len(frames), tokens), (1 - sure) / (tokens - 1), dtype=np.float32)
    probabilities[np.arange(len(frames)), list(frames)] = sure
    return np.log(probabilities)


def voice(
    hertz: np.ndarray, level: float = 0.3, creaky: float = 0.0, rate: int = 16_000
) -> np.ndarray:
    """A buzz with overtones, like a vowel, that has the given pitch at every sample.

    ``creaky`` makes every second pulse of the voice weaker, 0 to 1, as at the bottom of a voice.
    """
    phase = np.cumsum(hertz) / rate
    sound = np.zeros(hertz.size)
    for overtone in range(1, 40):
        frequency = overtone * hertz
        formants = sum(np.exp(-(((frequency - at) / 250) ** 2)) for at in (500, 1500, 2500))
        strength = (0.1 + formants) / overtone * (frequency < rate / 2 - 500)
        sound += strength * np.sin(2 * np.pi * overtone * phase)
    sound *= 1 - creaky * (np.floor(phase) % 2)
    edge = min(rate // 100, hertz.size // 2)
    sound[:edge] *= np.linspace(0, 1, edge)
    sound[-edge:] *= np.linspace(1, 0, edge)
    return (level * sound / np.abs(sound).max()).astype(np.float32)
