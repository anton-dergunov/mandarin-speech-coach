import json

import numpy as np
import pytest
from sounds import encode, silence, spoken, tone

from mandarin_speech_coach import SpeechCoachError, analyze
from mandarin_speech_coach.cli import table
from mandarin_speech_coach.pitch import Voice
from mandarin_speech_coach.plotting import save_picture

VOCABULARY = {"<pad>": 0, "|": 1, "我": 2, "买": 3, "卖": 4, "书": 5}


class StandIn:
    """Hears the same frames of 20 ms whatever the sound is."""

    name = "stand-in"
    revision = "1"
    vocabulary = VOCABULARY
    blank = 0
    frame_seconds = 0.02

    def __init__(self, frames: list[int]) -> None:
        self.frames = frames

    def log_probabilities(self, samples: np.ndarray) -> np.ndarray:
        assert len(self.frames) == samples.size // 320
        return spoken(self.frames, tokens=len(VOCABULARY))


@pytest.fixture
def recording() -> bytes:
    """A second of silence, two syllables, a pause, one more, and silence."""
    sound = [silence(1), tone(0.4), silence(0.4), tone(0.2), silence(1)]
    return encode(np.concatenate(sound), "wav", "pcm_s16le", 16_000)


@pytest.fixture
def model() -> StandIn:
    # Trimmed: 5 frames of silence, 20 of sound, 20 of pause, 10 of sound, 5 of silence.
    frames = [0] * 60
    frames[8] = 2
    frames[17] = 4  # 卖 instead of 买
    frames[30] = 1  # the model's word separator is no syllable
    frames[48] = 5
    return StandIn(frames)


def test_times_refer_to_the_original_recording(recording, model):
    analysis = analyze(recording, "我买书", model)

    assert analysis.duration == 3.0
    assert [(one.start, one.end) for one in analysis.target] == [
        pytest.approx(one, abs=0.011) for one in [(1.0, 1.21), (1.21, 1.4), (1.8, 2.0)]
    ]


def test_the_result_as_json_and_as_a_table(recording, model):
    analysis = analyze(recording, "我买书", model)

    result = json.loads(analysis.to_json())
    assert [one["pinyin"] for one in result["heard"]] == ["wo3", "mai4", "shu1"]
    assert result["pairs"][1] == {"target": 1, "heard": 1, "wrong": ["tone"]}
    assert result["model"] == {"name": "stand-in", "revision": "1"}
    assert table(analysis).splitlines()[2].split() == [
        *("买", "mǎi", "卖", "mài", "1.21–1.40", "2%", "tone")
    ]


def test_the_tones_as_spoken_are_in_the_result(recording, model):
    analysis = analyze(recording, "我买书", model)

    first = json.loads(analysis.to_json())["target"][0]
    assert (first["tone"], first["spoken"], first["reason"]) == (3, [2], "third before third")
    assert "3→2, third before third" in table(analysis).splitlines()[1]
    assert analyze(recording, "我买书", model, tones="331").target[0].spoken == (3,)


def test_nothing_heard(recording):
    analysis = analyze(recording, "我买书", StandIn([0] * 60))

    assert analysis.heard == ()
    assert [one.heard for one in analysis.pairs] == [None] * 3
    assert table(analysis).count("missing") == 3


def test_an_unknown_character_is_named(recording, model):
    with pytest.raises(SpeechCoachError, match="“買”"):
        analyze(recording, "我買书", model)


def test_pitch_is_in_the_result_at_the_times_of_the_original_recording(recording, model):
    analysis = analyze(recording, "我买书", model)

    result = json.loads(analysis.to_json())
    assert len(result["pitch"]["times"]) == len(result["pitch"]["semitones"])
    assert result["pitch"]["voice"]["median"] == pytest.approx(220, abs=3)
    assert result["pitch"]["voice_known_before"] is False
    said = result["target"][2]["melody"]["said"]
    assert said["points"] == pytest.approx([0] * 20, abs=0.3)
    assert 1.79 <= said["start"] < said["end"] <= 2.01
    assert set(result["target"][2]["melody"]["distance"]) == {"height", "shape"}


def test_a_known_voice_moves_the_curves(recording, model):
    higher = Voice(median=220 * 2 ** (3 / 12), lowest=100, highest=500)

    analysis = analyze(recording, "我买书", model, voice=higher)

    assert analysis.pitch.voice_known_before
    assert analysis.target[2].melody.said.points == pytest.approx([-3] * 20, abs=0.3)


def test_a_recording_without_a_voice_gets_reasons(model):
    noise = np.random.default_rng(1).normal(0, 0.1, 6_400).astype(np.float32)
    sound = [silence(1), noise, silence(0.4), noise[:3_200], silence(1)]

    analysis = analyze(encode(np.concatenate(sound), "wav", "pcm_s16le", 16_000), "我买书", model)

    assert analysis.pitch.voice is None
    assert {one.melody.said.reason for one in analysis.target} == {"no voice"}


def test_a_picture_is_drawn(recording, model, tmp_path):
    pytest.importorskip("matplotlib")
    path = tmp_path / "picture.png"

    save_picture(analyze(recording, "我买书", model), path)

    assert path.read_bytes().startswith(b"\x89PNG")


def test_a_syllable_is_compared_with_the_nearest_of_its_accepted_tones(recording, model):
    """Said high and level, 欢 in 喜欢 has its first tone, which is as right as the neutral one."""
    model.vocabulary = VOCABULARY | {"喜": 4, "欢": 5}
    lower = Voice(median=220 * 2 ** (-3 / 12), lowest=100, highest=500)

    last = analyze(recording, "我喜欢", model, voice=lower).target[2]

    assert last.spoken == (5, 1)
    assert last.melody.tone == 1
