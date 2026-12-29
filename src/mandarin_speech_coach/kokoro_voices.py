"""Speaks with Kokoro 1.1, on this computer. It is told our pinyin and reads no characters."""

from collections.abc import Sequence
from functools import cache
from itertools import pairwise
from typing import Any

import numpy as np

from mandarin_speech_coach.phrase import PhraseSyllable

MODEL = "hexgrad/Kokoro-82M-v1.1-zh"
REVISION = "01e7505bd6a7a2ac4975463114c3a7650a9f7218"
RATE = 24_000
_SEED = 1


def speak(syllables: Sequence[PhraseSyllable], said: Sequence[str], name: str, pace: float) -> Any:
    """Sound of 16 bits at ``RATE``. A ``pace`` of 0.8 is slower than its own."""
    import torch

    text = signs(syllables, said)
    model = _model()
    torch.manual_seed(_SEED)  # it adds noise
    # As its own code does: the style depends on the length of the text.
    sound = model(text, _styles(name)[len(text) - 1], pace)
    return (sound.numpy().clip(-1, 1) * 32_767).astype(np.int16)


def signs(syllables: Sequence[PhraseSyllable], said: Sequence[str]) -> str:
    """The alphabet that this version was trained with, `/` between words."""
    text = ""
    for (one, pinyin), (following, _) in pairwise([*zip(syllables, said, strict=True), (None, "")]):
        assert one is not None
        text += _sign(pinyin)
        if one.break_after:
            text += ", "
        elif following and following.word != one.word:
            text += "/"
    return text


def _sign(pinyin: str) -> str:
    from misaki.zh_frontend import ZH_MAP
    from pypinyin.contrib.tone_convert import to_finals, to_initials

    bare, tone = pinyin[:-1], pinyin[-1]
    initial = to_initials(bare, strict=True)
    final = to_finals(bare, strict=True, v_to_u=False)
    if final == "i" and initial in ("z", "c", "s"):
        final = "ii"
    elif final == "i" and initial in ("zh", "ch", "sh", "r"):
        final = "iii"
    return (ZH_MAP[initial] if initial else "") + ZH_MAP[final] + tone


@cache
def _model() -> Any:
    """On the processor: it needs 0.6 s for a phrase there, and the graphics chip is not safe to
    use from two threads, one of which analyses."""
    from kokoro import KModel

    files = {"config": _file("config.json"), "model": _file("kokoro-v1_1-zh.pth")}
    return KModel(repo_id=MODEL, **files).eval()


@cache
def _styles(name: str) -> Any:
    import torch

    return torch.load(_file(f"voices/{name}.pt"), weights_only=True)


def _file(name: str) -> str:
    from huggingface_hub import hf_hub_download

    return hf_hub_download(MODEL, name, revision=REVISION)
