"""The acoustic model: which sound is heard at which moment, without guessing from the context."""

import json
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any, Protocol

import numpy as np

BASELINE = "jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn"
BASELINE_REVISION = "99ccb2737be22b8bb50dcfcc39ad4d567fb90cfd"


class AcousticModel(Protocol):
    """A model trained with CTC: at every frame it gives each token, or none (blank), a chance."""

    @property
    def name(self) -> str: ...

    @property
    def revision(self) -> str: ...

    @property
    def vocabulary(self) -> Mapping[str, int]: ...

    @property
    def blank(self) -> int: ...

    @property
    def frame_seconds(self) -> float: ...

    def log_probabilities(self, samples: np.ndarray) -> np.ndarray:
        """16 kHz mono sound in, an array of (frames, tokens) out."""
        ...


class Wav2Vec2:
    """A wav2vec 2.0 model from Hugging Face that writes characters."""

    def __init__(self, name: str, revision: str) -> None:
        import torch
        from transformers import Wav2Vec2ForCTC

        self.name = name
        self.revision = revision
        self.vocabulary = vocabulary(name, revision)
        self._device = _device()
        network: Any = Wav2Vec2ForCTC.from_pretrained(
            name, revision=revision, use_safetensors=False, dtype=torch.float32
        )
        self._network = network.eval().to(self._device)
        self.blank: int = network.config.pad_token_id
        self.frame_seconds: float = network.config.inputs_to_logits_ratio / 16_000

    def log_probabilities(self, samples: np.ndarray) -> np.ndarray:
        import torch

        # The model was trained on sound of zero mean and unit variance.
        scaled = (samples - samples.mean()) / np.sqrt(samples.var() + 1e-7)
        with torch.inference_mode():
            batch = torch.from_numpy(scaled.astype(np.float32))[None].to(self._device)
            logits = self._network(batch).logits[0].float().cpu()
        return torch.log_softmax(logits, dim=-1).numpy()


@cache
def vocabulary(name: str = BASELINE, revision: str = BASELINE_REVISION) -> Mapping[str, int]:
    """The characters that a model from Hugging Face can write, without loading the model."""
    from huggingface_hub import hf_hub_download

    path = Path(hf_hub_download(name, "vocab.json", revision=revision))
    found: dict[str, int] = json.loads(path.read_text(encoding="utf-8"))
    return found


@cache
def baseline() -> AcousticModel:
    """The default model, loaded on the first call. The first ever call downloads 1.2 GB."""
    return Wav2Vec2(BASELINE, BASELINE_REVISION)


def _device() -> str:
    import torch

    if torch.backends.mps.is_available():
        return "mps"
    return "cuda" if torch.cuda.is_available() else "cpu"
