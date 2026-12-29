# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["mlx-audio==0.6.13", "mlx-whisper==0.4.3", "numpy>=2"]
# ///
"""Writes down what two unrelated recognizers hear: `uv run recognize.py whisper|qwen jobs.json`.

The file holds a list of `id` and `wav` (16 kHz mono). Nothing in it tells what a caption says.
Neither recognizer is a system that the test sets judge.
"""

import json
import sys
import time
import wave
from collections.abc import Callable
from pathlib import Path

import numpy as np

MODELS = {
    "whisper": "mlx-community/whisper-large-v3-turbo",
    "qwen": "mlx-community/Qwen3-ASR-1.7B-8bit",
}


def samples(path: str) -> np.ndarray:
    with wave.open(path, "rb") as file:
        assert (file.getframerate(), file.getnchannels(), file.getsampwidth()) == (16_000, 1, 2)
        found = np.frombuffer(file.readframes(file.getnframes()), dtype="<i2")
    # Both models were made for sentences, and a phrase of a second needs some room around it.
    return np.pad(found.astype(np.float32) / 32_768, 4_800)


def whisper() -> Callable[[np.ndarray], str]:
    import mlx_whisper

    def write(sound: np.ndarray) -> str:
        found = mlx_whisper.transcribe(
            sound,
            path_or_hf_repo=MODELS["whisper"],
            language="zh",
            temperature=0.0,
            condition_on_previous_text=False,
        )
        return str(found["text"])

    return write


def qwen() -> Callable[[np.ndarray], str]:
    from mlx_audio.stt.utils import load_model

    model = load_model(MODELS["qwen"])
    return lambda sound: str(model.generate(sound, language="Chinese", temperature=0.0).text)


def main() -> None:
    name, jobs = sys.argv[1], Path(sys.argv[2])
    output = jobs.with_name(f"{jobs.stem}-{name}.jsonl")
    lines = output.read_text("utf-8").splitlines() if output.exists() else []
    done = {json.loads(line)["id"] for line in lines}
    pending = [one for one in json.loads(jobs.read_text("utf-8")) if one["id"] not in done]
    write = {"whisper": whisper, "qwen": qwen}[name]()
    started = time.perf_counter()
    with output.open("a", encoding="utf-8") as file:
        for number, one in enumerate(pending, 1):
            row = {"id": one["id"], "text": write(samples(one["wav"]))}
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            if number % 50 == 0 or number == len(pending):
                file.flush()
                took = time.perf_counter() - started
                print(f"{name}: {number}/{len(pending)}, {took:.0f} s", flush=True)


if __name__ == "__main__":
    main()
