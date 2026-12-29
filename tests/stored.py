"""Results of the real analysis, stored for tests that must run without the acoustic model.

`tests/data/heard` holds what the model said about a sample recording, cut down to the characters
that matter. `tests/data/analyses` holds what the library makes of it. The web tests read the
second folder too. To make both again: `uv run python tests/stored.py`.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from mandarin_speech_coach import Analysis, analyze
from mandarin_speech_coach.acoustic import AcousticModel

SAMPLES = Path(__file__).parents[1] / "samples"
DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Case:
    sample: str
    phrase: str
    silent: bool = False
    """The model hears nothing at all."""


CASES = {
    "as-expected": Case("weather", "今天天气很好"),
    "one-mistake": Case("weather-one-mistake", "今天天气很好"),
    "two-mistakes": Case("weather-two-mistakes", "今天天气很好"),
    "wrong-sound": Case("weather-wrong-sound", "今天天气很好"),
    "one-too-many": Case("weather", "今天天气好"),
    "nothing-heard": Case("weather", "今天天气很好", silent=True),
    "long": Case("cinema", "明天我想跟老师一起去北京看电影"),
}


class StoredModel:
    """Says about one recording what the real model said."""

    blank = 0

    def __init__(self, sample: str, silent: bool = False) -> None:
        stored = json.loads((DATA / "heard" / f"{sample}.json").read_text("utf-8"))
        self.name: str = stored["name"]
        self.revision: str = stored["revision"]
        self.frame_seconds: float = stored["frame_seconds"]
        self.vocabulary = {one: number for number, one in enumerate(stored["vocabulary"])}
        self.output = np.array(stored["log_probabilities"], dtype=np.float32)
        if silent:
            self.output[:, self.blank] = 1  # above every other one

    def log_probabilities(self, samples: np.ndarray) -> np.ndarray:
        return self.output


def analysis(name: str) -> Analysis:
    case = CASES[name]
    return analyze(recording(name), case.phrase, StoredModel(case.sample, case.silent))


def recording(name: str) -> Path:
    return SAMPLES / f"{CASES[name].sample}.wav"


def result(name: str) -> dict:
    return json.loads((DATA / "analyses" / f"{name}.json").read_text("utf-8"))


def _store_output(model: AcousticModel, sample: str) -> None:
    from mandarin_speech_coach.alignment import best_path
    from mandarin_speech_coach.audio import load

    output = model.log_probabilities(load(SAMPLES / f"{sample}.wav").samples)
    phrases = "".join(one.phrase for one in CASES.values() if one.sample == sample)
    wanted = {model.vocabulary[one] for one in phrases} | set(best_path(output, model.blank))
    tokens = [model.blank, *sorted(wanted)]
    characters = {token: character for character, token in model.vocabulary.items()}
    frames = [[round(float(one), 3) for one in frame] for frame in output[:, tokens]]
    stored = {
        "name": model.name,
        "revision": model.revision,
        "frame_seconds": model.frame_seconds,
        "vocabulary": [characters[one] for one in tokens],
        "log_probabilities": frames,
    }
    text = json.dumps(stored, ensure_ascii=False)
    (DATA / "heard" / f"{sample}.json").write_text(text + "\n", "utf-8")


if __name__ == "__main__":
    from mandarin_speech_coach.acoustic import baseline

    for one in sorted({case.sample for case in CASES.values()}):
        _store_output(baseline(), one)
    for name in CASES:
        (DATA / "analyses" / f"{name}.json").write_text(analysis(name).to_json() + "\n", "utf-8")
