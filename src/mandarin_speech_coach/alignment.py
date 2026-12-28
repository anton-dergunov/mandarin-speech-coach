"""When each character was said, and which characters were heard, from one output of the model."""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import groupby, pairwise

import numpy as np

from mandarin_speech_coach.audio import Stretch
from mandarin_speech_coach.errors import AlignmentError

BORDER = 0.8
"""Where in the gap between two spikes the next syllable begins, as a share of the gap.

The spike comes shortly after its syllable has begun, so most of a gap belongs to the syllable
before it. Chosen on hand-checked times: see "Alignment" in docs/models-and-data.md.
"""
MAX_GROWTH_SECONDS = 0.5
"""How far a character may reach beyond its spike, for rooms too noisy to have silent pauses."""


@dataclass(frozen=True)
class Spike:
    """The frames in which the model is busy with one character, usually far fewer than it lasts."""

    start: int
    end: int
    confidence: float


def align(log_probabilities: np.ndarray, tokens: Sequence[int], blank: int) -> list[Spike]:
    """The most likely place of every token, given that all are said in this order."""
    import torch
    from torchaudio.functional import forced_align

    # The same token twice in a row needs a blank between, or it would read as one.
    needed = len(tokens) + sum(one == following for one, following in pairwise(tokens))
    if len(log_probabilities) < needed:
        raise AlignmentError(f"The recording is too short for a phrase of {len(tokens)} syllables.")

    path, scores = forced_align(
        torch.from_numpy(log_probabilities)[None], torch.tensor([list(tokens)]), blank=blank
    )
    probabilities = scores[0].exp().tolist()
    spikes = []
    start = 0
    for token, run in groupby(path[0].tolist()):
        end = start + len(list(run))
        if token != blank:
            spikes.append(Spike(start, end, sum(probabilities[start:end]) / (end - start)))
        start = end
    return spikes


def widen(
    spikes: Sequence[Stretch],
    silences: Sequence[Stretch],
    duration: float,
    border_share: float = BORDER,
    growth: float = MAX_GROWTH_SECONDS,
) -> list[Stretch]:
    """Let the characters fill the gaps between them, except where the recording is silent.

    All times are in seconds. Neighbours meet at ``border_share`` of the gap; a pause stays a pause.
    """
    starts = [start for start, _ in spikes]
    ends = [end for _, end in spikes]
    new_starts = []
    new_ends = []
    for before, after in zip([None, *ends], [*starts, None], strict=True):
        left = 0.0 if before is None else before
        right = duration if after is None else after
        pauses = [
            (max(start, left), min(end, right))
            for start, end in silences
            if min(end, right) > max(start, left)
        ]
        border = left + border_share * (right - left)
        if before is not None:
            limit = pauses[0][0] if pauses else right if after is None else border
            new_ends.append(min(limit, before + growth))
        if after is not None:
            limit = pauses[-1][1] if pauses else left if before is None else border
            new_starts.append(max(limit, after - growth))
    return list(zip(new_starts, new_ends, strict=True))


def best_path(log_probabilities: np.ndarray, blank: int) -> list[int]:
    """The tokens that were heard: the best one of every frame, repetitions merged."""
    return [int(token) for token, _ in groupby(log_probabilities.argmax(axis=1)) if token != blank]
