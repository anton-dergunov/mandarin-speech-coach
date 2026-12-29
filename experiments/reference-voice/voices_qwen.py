# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["mlx-audio==0.6.13", "numpy>=2"]
# ///
"""Speaks the jobs of a file with Qwen3-TTS on Apple silicon: `uv run voices_qwen.py jobs.json`.

It takes no pinyin, only characters.
"""

import json
import sys
import wave
from pathlib import Path

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model


def main() -> None:
    jobs = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    model = load_model(jobs[0]["repository"])
    for job in jobs:
        mx.random.seed(job["seed"])
        parts = list(
            model.generate_custom_voice(
                text=job["phrase"], speaker=job["voice"], language="Chinese", instruct=""
            )
        )
        sound = np.concatenate([np.array(one.audio) for one in parts])
        path = Path(job["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(parts[0].sample_rate)
            file.writeframes((sound.clip(-1, 1) * 32_767).astype("<i2").tobytes())


if __name__ == "__main__":
    main()
