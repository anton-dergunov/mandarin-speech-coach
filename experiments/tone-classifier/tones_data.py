"""The syllables that the tone classifier learns from, and the way of its answers to the test sets.

    speech = load("train")          # or "validation", "aishell-3", "learners-development", ...
    speech.curves.shape             # (syllables, 20)

Rows follow each other as they were said, so the neighbours of a syllable are the rows beside it,
as long as `sentence` is the same. `tones_run.py` makes the files.
"""

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, fields
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
OUTPUT = ROOT / "data" / "experiments" / "tone-classifier"
SCORES = ROOT / "data" / "experiments" / "test-sets" / "scores"

TONES = (1, 2, 3, 4, 5)
"""5 is the neutral tone. Column 0 of the probabilities belongs to tone 1."""
TRAINING_PARTS = ("train", "validation")
TEST_PARTS = (
    "aishell-3",
    "csmsc",
    "learners-development",
    "learners-test",
    "ompal-natives",
    "ramc",
    "youtube",
)


@dataclass(frozen=True)
class Speech:
    """Syllables, one row each, and the sentences that they belong to."""

    curves: np.ndarray
    """(syllables, 20): semitones above the speaker's median, NaN where there is no voice."""
    voiced: np.ndarray
    """The share of the final that is voiced, 0 to 1."""
    loudness: np.ndarray
    """Decibels above the middle syllable of the sentence."""
    seconds: np.ndarray
    start: np.ndarray
    """Seconds from the beginning of the recording. A gap before the next syllable is a pause."""
    tone: np.ndarray
    """1 to 5. The label if the set has any, else the first tone that our rules expect. For learners
    it is what they *should* have said."""
    accepted: np.ndarray
    """(syllables, 5): the tones that count as right. For training only the label, in the test sets
    all that our rules accept."""
    half_third: np.ndarray
    """A third tone right before a first, second, fourth or neutral one: mostly just low."""
    break_after: np.ndarray
    """The end of the sentence, or a break inside it. AISHELL-3's training part marks the breaks
    that were heard, the other sets have only punctuation or nothing."""
    position: np.ndarray
    """In the sentence, from 0."""
    character: np.ndarray
    initial: np.ndarray
    final: np.ndarray
    sentence: np.ndarray
    """The row of its sentence in the arrays below."""

    sentence_id: np.ndarray
    text: np.ndarray
    speaker: np.ndarray
    sex: np.ndarray
    """`male`, `female`, or empty if the set does not say."""
    part: np.ndarray
    median_hertz: np.ndarray
    """Of the speaker: hertz = median_hertz * 2 ** (semitones / 12)."""

    def __len__(self) -> int:
        return len(self.tone)


OF_SENTENCES = ("sentence_id", "text", "speaker", "sex", "part", "median_hertz")


def load(part: str) -> Speech:
    """One part. The test half of the learners is for one look at a finished model."""
    if part not in (*TRAINING_PARTS, *TEST_PARTS):
        raise ValueError(f"No part {part!r}. There are {', '.join(TRAINING_PARTS + TEST_PARTS)}.")
    name = "train" if part in TRAINING_PARTS else "test-sets"
    path = OUTPUT / f"{name}.npz"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. `tones_run.py build` makes it.")
    with np.load(path) as file:
        return select(Speech(**{one.name: file[one.name] for one in fields(Speech)}), part)


def select(speech: Speech, part: str) -> Speech:
    """Only the sentences of this part, numbered from 0 again."""
    kept = speech.part == part
    rows = kept[speech.sentence]
    new_number = np.cumsum(kept) - 1
    values = {
        one.name: getattr(speech, one.name)[kept if one.name in OF_SENTENCES else rows]
        for one in fields(Speech)
    }
    return Speech(**values | {"sentence": new_number[values["sentence"]]})


def half_thirds(tones: Sequence[int], breaks: Sequence[bool]) -> list[bool]:
    return [
        tone == 3 and not at_break and following != 3
        for tone, at_break, following in zip(tones, breaks, [*tones[1:], 3], strict=True)
    ]


def save_scores(system: str, answers: Iterable[tuple[Speech, np.ndarray]]) -> Path:
    """Writes the file from which `experiments/test-sets/sets_run.py score SYSTEM` works.

    ``answers``: for each part its five probabilities per syllable, (syllables, 5). A row of NaN
    means "no answer". The score is how unlikely the accepted tones are: -log of their sum.
    """
    lines = []
    for speech, probabilities in answers:
        found = np.asarray(probabilities, dtype=float)
        if found.shape != (len(speech), len(TONES)):
            raise ValueError(f"Expected {(len(speech), len(TONES))}, not {found.shape}.")
        silent = np.isnan(found).any(axis=1)
        if np.any(np.abs(found[~silent].sum(axis=1) - 1) > 1e-3) or np.any(found[~silent] < 0):
            raise ValueError("These are no probabilities: every row must add up to 1.")
        scores = -np.log(np.clip((found * speech.accepted).sum(axis=1), 1e-9, 1))
        named = np.where(silent, 0, np.nan_to_num(found).argmax(axis=1) + 1)
        for number, name in enumerate(speech.sentence_id):
            here = np.flatnonzero(speech.sentence == number)
            row = {
                "id": str(name),
                "tone": [None if silent[one] else round(float(scores[one]), 4) for one in here],
                "heard_tone": [None if silent[one] else int(named[one]) for one in here],
            }
            lines.append(json.dumps(row) + "\n")
    path = SCORES / f"{system}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(lines), "utf-8")
    return path
