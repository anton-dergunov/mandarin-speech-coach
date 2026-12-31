import json
from dataclasses import fields
from pathlib import Path

import numpy as np
import pytest
import tones_data
import tones_run

RESERVED = Path(__file__).parents[1] / "experiments" / "test-sets" / "reserved.json"


def speech(*sentences: tuple[str, list[int]]) -> tones_data.Speech:
    """Sentences as (part, tones). The first number of a curve is the row, to follow it."""
    tones = [tone for _, own in sentences for tone in own]
    size = len(tones)
    by_syllable = {
        "curves": np.repeat(np.arange(size, dtype=float)[:, None], 20, axis=1),
        "tone": np.array(tones),
        "accepted": np.array([[tone == one for one in tones_data.TONES] for tone in tones]),
        "sentence": np.repeat(np.arange(len(sentences)), [len(own) for _, own in sentences]),
    }
    by_sentence = {
        "sentence_id": np.array([f"s{number}" for number in range(len(sentences))]),
        "part": np.array([part for part, _ in sentences]),
    }
    filled = {
        one.name: np.zeros(len(sentences) if one.name in tones_data.OF_SENTENCES else size)
        for one in fields(tones_data.Speech)
    }
    return tones_data.Speech(**filled | by_syllable | by_sentence)


def test_a_part_keeps_its_own_syllables_and_counts_from_zero():
    found = tones_data.select(
        speech(("train", [1, 2]), ("validation", [3]), ("train", [4, 5])), "train"
    )

    assert found.sentence.tolist() == [0, 0, 1, 1]
    assert found.sentence_id.tolist() == ["s0", "s2"]
    assert found.tone.tolist() == [1, 2, 4, 5]
    assert found.curves[:, 0].tolist() == [0, 1, 3, 4]


def test_only_a_third_tone_before_another_tone_is_half():
    tones = [3, 3, 1, 3, 4, 3, 5, 3]
    breaks = [False, False, False, True, False, False, False, True]

    assert tones_data.half_thirds(tones, breaks) == [
        False,  # before another third
        True,
        False,
        False,  # before a break
        False,
        True,  # before a neutral one
        False,
        False,  # at the end
    ]


def test_validation_has_only_new_speakers_and_nobody_is_reserved():
    reserved = set(json.loads(RESERVED.read_text("utf-8"))["aishell-3"])
    people = [f"new{number:03}" for number in range(60)] + sorted(reserved)
    gender = {one: ("male", "female")[number % 2] for number, one in enumerate(people)}
    known = {"old1", "old2"}
    parts = tones_run.choose_speakers(gender, dict.fromkeys(people, 300), known, reserved)

    held_out = [one for one, part in parts.items() if part == "validation"]
    assert len(parts) == 22
    assert sorted(gender[one] for one in held_out) == ["female"] * 5 + ["male"] * 5
    assert not known & set(held_out)
    assert not reserved & set(parts)


def test_a_score_is_high_when_the_accepted_tone_is_unlikely(tmp_path, monkeypatch):
    monkeypatch.setattr(tones_data, "SCORES", tmp_path)
    answers = np.array([[0.9, 0.1, 0, 0, 0], [0.9, 0.1, 0, 0, 0], [np.nan] * 5])
    path = tones_data.save_scores("mine", [(speech(("x", [1, 2]), ("x", [3])), answers)])
    first, second = map(json.loads, path.read_text("utf-8").splitlines())

    assert first["tone"] == pytest.approx([-np.log(0.9), -np.log(0.1)], abs=1e-3)
    assert first["heard_tone"] == [1, 1]
    assert second == {"id": "s1", "tone": [None], "heard_tone": [None]}


def test_scores_that_are_no_probabilities_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(tones_data, "SCORES", tmp_path)
    with pytest.raises(ValueError, match="no probabilities"):  # logits, the usual mistake
        tones_data.save_scores("mine", [(speech(("x", [1])), np.array([[2.0, 0, -1, 0, 0]]))])


def test_the_test_half_of_the_learners_has_to_be_named():
    with pytest.raises(ValueError, match="learners-test"):
        tones_data.load("learners")
