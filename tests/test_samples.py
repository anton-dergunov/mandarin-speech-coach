"""The real model on the sample recordings. Slow: `uv run pytest -m slow`."""

import json
from pathlib import Path

import numpy as np
import pytest

from mandarin_speech_coach import analyze

SAMPLES = Path(__file__).parents[1] / "samples"
SPOKEN = json.loads((SAMPLES / "times.json").read_text("utf-8"))
STORED = json.loads((Path(__file__).parent / "data" / "samples.json").read_text("utf-8"))


@pytest.mark.slow
@pytest.mark.parametrize("name", SPOKEN)
def test_a_sample_is_analyzed_as_before_and_as_it_was_spoken(name):
    spoken, stored = SPOKEN[name], STORED[name]

    analysis = analyze(SAMPLES / f"{name}.wav", spoken["phrase"])

    assert "".join(one.character for one in analysis.heard) == stored["heard"]
    times = [(one.start, one.end) for one in analysis.target]
    for found, before in zip(times, stored["times"], strict=True):
        assert found == pytest.approx(before, abs=0.05)

    assert [one.character for one in analysis.target] == [one[0] for one in spoken["syllables"]]
    starts, ends = zip(*times, strict=True)
    _, true_starts, true_ends = zip(*spoken["syllables"], strict=True)
    assert starts == pytest.approx(true_starts, abs=0.08)
    # The synthesizer counts the silence at the end to the last syllable.
    assert ends[:-1] == pytest.approx(true_ends[:-1], abs=0.08)

    # The prototype had leaps by an octave here, down to 75 Hz.
    for one in analysis.target:
        points = one.melody.said.points
        assert points is not None, one.melody.said.reason
        known = [point for point in points if point is not None]
        assert np.abs(np.diff(known)).max() < 6
