# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["kokoro==0.9.4", "misaki[zh]==0.9.4"]
# ///
"""Speaks the jobs of a file with Kokoro: `uv run voices_kokoro.py jobs.json`.

A job has a repository, a voice, the phrase, its syllables and perhaps the pinyin to say, and the
WAV file to write. Pinyin goes past Kokoro's own reading: we make the sound signs of it ourselves.
"""

import json
import os
import sys
import wave
from functools import cache
from pathlib import Path

os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"

import torch  # noqa: E402
from kokoro import KModel, KPipeline  # noqa: E402
from misaki.zh import ZHG2P  # noqa: E402
from misaki.zh_frontend import ZH_MAP  # noqa: E402
from pypinyin.contrib.tone_convert import to_finals, to_initials  # noqa: E402

RATE = 24_000
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
NEW = "hexgrad/Kokoro-82M-v1.1-zh"


@cache
def pipeline(repository: str) -> KPipeline:
    model = KModel(repo_id=repository).eval().to(DEVICE)
    return KPipeline(lang_code="z", repo_id=repository, model=model, en_callable=lambda text: "")


def signs(repository: str, pinyin: str) -> str:
    """`hao3` in the alphabet that this version was trained with."""
    if repository != NEW:
        return str(ZHG2P.py2ipa(pinyin)).replace(chr(815), "")
    bare, tone = pinyin[:-1], pinyin[-1]
    initial = to_initials(bare, strict=True)
    final = to_finals(bare, strict=True, v_to_u=False)
    if final == "i" and initial in ("z", "c", "s"):
        final = "ii"
    elif final == "i" and initial in ("zh", "ch", "sh", "r"):
        final = "iii"
    return (ZH_MAP[initial] if initial else "") + ZH_MAP[final] + tone


def told(repository: str, syllables: list[dict], said: list[str]) -> str:
    text = ""
    for number, (one, pinyin) in enumerate(zip(syllables, said, strict=True)):
        text += signs(repository, pinyin)
        following = syllables[number + 1] if number + 1 < len(syllables) else None
        if one["break_after"]:
            text += ", "
        elif following and following["word"] != one["word"]:
            text += "/" if repository == NEW else " "
    return text


def main() -> None:
    torch.set_num_threads(1)
    for job in json.loads(Path(sys.argv[1]).read_text("utf-8")):
        path = Path(job["path"])
        speaker = pipeline(job["repository"])
        torch.manual_seed(job["seed"])  # it adds noise
        if job["said"]:
            text = told(job["repository"], job["syllables"], job["said"])
        else:
            text, _ = speaker.g2p(job["phrase"])
        # As its own code does: the style depends on the length of the text.
        style = speaker.load_voice(job["voice"])[len(text) - 1]
        sound = speaker.model(text, style, 1.0)
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes((sound.cpu().numpy().clip(-1, 1) * 32_767).astype("<i2").tobytes())
        path.with_suffix(".txt").write_text(text, "utf-8")


if __name__ == "__main__":
    main()
