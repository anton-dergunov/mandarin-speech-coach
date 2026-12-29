# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["kokoro==0.9.4", "misaki[zh]==0.9.4"]
# ///
"""Speaks the sample phrases and writes down when each syllable was said: `uv run make_samples.py`.

The times come from the synthesizer itself, which decides how long every sound lasts before it
speaks. So they are known, and not measured by an aligner.
"""

import json
import re
import wave
from pathlib import Path

import numpy as np
import torch
from kokoro import KModel, KPipeline

REPOSITORY = "hexgrad/Kokoro-82M"
RATE = 24_000
FRAME = 600  # samples that one unit of duration lasts
LEAD = 0.045
"""The sound comes this many seconds before the time that the durations add up to.

Measured on 20 recordings by the hiss of x, q, j, sh and s, which is easy to see in the high
frequencies: 45 ms for one voice, 40 ms for the other. Kokoro's own code corrects by 75 ms, marked
as a guess.
"""
PHRASES = {
    "machine-learning": ("zf_xiaoxiao", "我喜欢机器学习"),
    "thanks": ("zm_yunxi", "谢谢"),
    "exhibition-hall": ("zf_xiaoxiao", "展览馆"),
    "fine-thanks": ("zm_yunxi", "你好，我很好"),
    "weather": ("zf_xiaoxiao", "今天天气很好"),
    "teacher": ("zm_yunxi", "他不是老师"),
    "cinema": ("zm_yunxi", "明天我想跟老师一起去北京看电影"),
    "weather-two-mistakes": ("zf_xiaoxiao", "今天天气很好"),
    "weather-one-mistake": ("zf_xiaoxiao", "今天天气很好"),
    "weather-wrong-sound": ("zf_xiaoxiao", "今天天气很好"),
}
SAID_INSTEAD = {
    "weather-two-mistakes": "今天天骑很号",
    "weather-one-mistake": "今天天气很号",
    "weather-wrong-sound": "今天天记很好",
}
"""Mistakes on purpose: other characters, with a wrong tone or a wrong consonant for the phrase."""

# A syllable: its sounds, the arrow of its tone, and an `n` or `ŋ` that closes it.
SYLLABLE = re.compile(r"[^→↗↓↘\s,]+[→↗↓↘](?:[nŋ](?![aeiouyəɤɛʊɨɥjw]))?")


def main() -> None:
    folder = Path(__file__).parent
    pipeline = KPipeline(lang_code="z", repo_id=REPOSITORY, model=KModel(repo_id=REPOSITORY).eval())
    times = {}
    for name, (voice, phrase) in PHRASES.items():
        torch.manual_seed(0)  # the synthesizer adds noise
        (spoken,) = pipeline(SAID_INSTEAD.get(name, phrase), voice=voice)
        # One duration before the first sound, one for every sound, one after the last.
        borders = np.cumsum(spoken.pred_dur.numpy()) * FRAME / RATE
        syllables = [
            [round(float(borders[at]) - LEAD, 3) for at in one.span()]
            for one in SYLLABLE.finditer(spoken.phonemes)
        ]
        characters = [one for one in phrase if one != "，"]
        print(phrase, spoken.phonemes, syllables)
        assert len(syllables) == len(characters), "a syllable was cut wrongly"
        times[name] = {
            "phrase": phrase,
            "voice": voice,
            "syllables": [[one, *span] for one, span in zip(characters, syllables, strict=True)],
        }
        samples = (spoken.audio.numpy().clip(-1, 1) * 32_767).astype("<i2")
        assert abs(samples.size / RATE - borders[-1]) < 0.001
        with wave.open(str(folder / f"{name}.wav"), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes(samples.tobytes())
    rows = ",\n".join(
        f"{json.dumps(name)}: {json.dumps(entry, ensure_ascii=False)}"
        for name, entry in times.items()
    )
    (folder / "times.json").write_text(f"{{\n{rows}\n}}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
