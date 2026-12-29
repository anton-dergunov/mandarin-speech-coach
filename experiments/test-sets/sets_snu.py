"""A ready model that writes initials and finals with tones, only to compare with.

`snu-nia-12/wav2vec2-large-xlsr-53_nia12_phone-pinyin_chinese` has no licence, so neither the
weights nor anything made from them leaves this computer.
"""

import json
import re
from collections.abc import Sequence
from typing import Any

import numpy as np
from sets_items import OUTPUT

from mandarin_speech_coach import acoustic
from mandarin_speech_coach.alignment import align
from mandarin_speech_coach.phrase import PhraseSyllable
from mandarin_speech_coach.pinyin import NEUTRAL_TONE

FOLDER = OUTPUT / "snu"
CONVERTED = FOLDER / "converted"
BLANK = 0

_INITIALS = ("zh", "ch", "sh", *"bpmfdtnlgkhjqxrzcsw")
_NAMES = [
    (r"^w2v_encoder\.proj\.", "lm_head."),
    (r"^w2v_encoder\.w2v_model\.", "wav2vec2."),
    (r"^wav2vec2\.mask_emb$", "wav2vec2.masked_spec_embed"),
    (r"^wav2vec2\.layer_norm\.", "wav2vec2.feature_projection.layer_norm."),
    (r"\.post_extract_proj\.", ".feature_projection.projection."),
    (r"(\.conv_layers\.\d+)\.0\.", r"\1.conv."),
    (r"(\.conv_layers\.\d+)\.2\.1\.", r"\1.layer_norm."),
    (r"\.pos_conv\.0\.weight_g$", ".pos_conv_embed.conv.parametrizations.weight.original0"),
    (r"\.pos_conv\.0\.weight_v$", ".pos_conv_embed.conv.parametrizations.weight.original1"),
    (r"\.pos_conv\.0\.bias$", ".pos_conv_embed.conv.bias"),
    (r"\.self_attn_layer_norm\.", ".layer_norm."),
    (r"\.self_attn\.", ".attention."),
    (r"\.fc1\.", ".feed_forward.intermediate_dense."),
    (r"\.fc2\.", ".feed_forward.output_dense."),
]


class _Ignored:
    """Stands in for fairseq's word list, so that nothing of the file has to be executed."""


def convert() -> None:
    """The file is a checkpoint of fairseq, in spite of its name. Transformers cannot read it."""
    import torch
    from transformers import Wav2Vec2Config, Wav2Vec2ForCTC

    allowed: Any = [(_Ignored, "fairseq.data.dictionary.Dictionary")]
    with torch.serialization.safe_globals(allowed):
        found = torch.load(
            FOLDER / "pytorch_model.bin", map_location="cpu", mmap=True, weights_only=True
        )
    weights = {}
    for name, values in found["model"].items():
        for pattern, new in _NAMES:
            name = re.sub(pattern, new, name)
        weights[name] = values
    with torch.device("meta"):
        network = Wav2Vec2ForCTC(Wav2Vec2Config.from_json_file(FOLDER / "config.json"))
    wanted = set(network.state_dict())
    print("not needed:", sorted(set(weights) - wanted), "missing:", sorted(wanted - set(weights)))
    kept = {name: values for name, values in weights.items() if name in wanted}
    network.load_state_dict(kept, strict=True, assign=True)
    network.save_pretrained(CONVERTED)


class Snu(acoustic.Wav2Vec2):
    def __init__(self) -> None:
        import torch
        from transformers import Wav2Vec2ForCTC

        self.name = "snu-nia-12"
        self.vocabulary = json.loads((FOLDER / "vocab.json").read_text("utf-8"))
        self._device = acoustic._device()
        network: Any = Wav2Vec2ForCTC.from_pretrained(CONVERTED, dtype=torch.float32)
        self._network = network.eval().to(self._device)
        self.finals: dict[str, dict[int, int]] = {}
        for name, token in self.vocabulary.items():
            if name[-1] in "12345":
                self.finals.setdefault(name[:-1], {})[int(name[-1])] = token


def units(pinyin: str) -> tuple[str, str]:
    """In the spelling of the model: ``w`` is an initial, but ``yan`` is a final."""
    bare = pinyin.rstrip("12345").replace("ü", "u:")
    initial = next((one for one in _INITIALS if bare.startswith(one)), "")
    return initial, bare[len(initial) :]


def scores(model: Snu, samples: np.ndarray, phrase: Sequence[PhraseSyllable]) -> dict[str, Any]:
    """As for the baseline: how little the model believes in each part where it must be.

    It has a neutral tone for few finals only. Without one it cannot judge the tone.
    """
    tokens: list[int] = []
    places: list[tuple[int | None, int | None]] = []
    parts = [units(one.pinyin) for one in phrase]
    for one, (initial, final) in zip(phrase, parts, strict=True):
        at: list[int | None] = [None, None]
        if initial:
            at[0] = len(tokens)
            tokens.append(model.vocabulary[initial])
        if tones := model.finals.get(final):
            usual = next((tone for tone in one.spoken if tone in tones), min(tones))
            at[1] = len(tokens)
            tokens.append(tones[usual])
        places.append((at[0], at[1]))
    found = model.log_probabilities(samples)
    spikes = align(found, tokens, BLANK)
    probabilities = np.exp(found)

    def belief(at: int, wanted: Sequence[int], among: Sequence[int] | None = None) -> float:
        here = probabilities[spikes[at].start : spikes[at].end]
        all_of = here[:, among].sum(axis=1) if among else 1 - here[:, BLANK]
        return float((here[:, list(wanted)].sum(axis=1) / (all_of + 1e-9)).mean())

    def score(share: float) -> float:
        return round(float(-np.log(np.clip(share, 1e-6, 1))), 4)

    by_tone = {
        tone: [tones[tone] for tones in model.finals.values() if tone in tones]
        for tone in range(1, NEUTRAL_TONE + 1)
    }
    every = [token for some in by_tone.values() for token in some]
    result: dict[str, Any] = {"initial": [], "final": [], "tone": [], "heard_tone": []}
    for one, (_, final), (first, second) in zip(phrase, parts, places, strict=True):
        result["initial"].append(None if first is None else score(belief(first, [tokens[first]])))
        if second is None:
            for part in ("final", "tone", "heard_tone"):
                result[part].append(None)
            continue
        tones = model.finals[final]
        result["final"].append(score(belief(second, list(tones.values()))))
        accepted = {*one.spoken, one.tone}
        # Whoever says a neutral syllable without a unit for it cannot be right for this model.
        judged = accepted <= set(tones)
        share = sum(belief(second, by_tone[tone], every) for tone in accepted)
        result["tone"].append(score(share) if judged else None)
        likely = {tone: belief(second, some, every) for tone, some in by_tone.items()}
        result["heard_tone"].append(max(likely, key=lambda tone: likely[tone]))
    return result


def spelled(model: Snu, samples: np.ndarray) -> str:
    """What it writes, to see whether it works at all."""
    from mandarin_speech_coach.alignment import best_path

    names = {token: name for name, token in model.vocabulary.items()}
    return " ".join(names[one] for one in best_path(model.log_probabilities(samples), BLANK))
