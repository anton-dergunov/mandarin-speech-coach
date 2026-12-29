"""Did a voice say 长 as cháng or as zhǎng? Compares sound with sound, see `readings` in config.json.

    uv run --env-file .env python experiments/reference-voice/reference_run.py speak \
        --system wavenet --way swapped      # and the other systems of `readings`
    uv run python experiments/reference-voice/readings.py
"""

import json
from typing import Any

import numpy as np
import torch
from reference_run import CONFIG, HERE, PHRASES, SOUND

from mandarin_speech_coach import audio
from mandarin_speech_coach.acoustic import baseline
from mandarin_speech_coach.phrase import parse_phrase
from mandarin_speech_coach.pipeline import syllable_times

SPEC = CONFIG["readings"]
TRAPS = [(int(number), int(at)) for number, one in SPEC["swapped"].items() for at in one]
LAYERS = range(1, 25, 2)

Voice = tuple[str, str]


def features(system: str, voice: str, way: str, number: int) -> dict[int, np.ndarray]:
    """For each trap in the phrase an array of (layer, thirds of the syllable x width)."""
    model: Any = baseline()
    sound = audio.load(SOUND / system / voice / way / f"{number:02}-1.wav")
    scaled = (sound.samples - sound.samples.mean()) / np.sqrt(sound.samples.var() + 1e-7)
    batch = torch.from_numpy(scaled.astype(np.float32))[None].to(model._device)
    with torch.inference_mode():
        answer = model._network(batch, output_hidden_states=True)
    logits = torch.log_softmax(answer.logits[0].float().cpu(), dim=-1).numpy()
    layers = np.stack([answer.hidden_states[one][0].float().cpu().numpy() for one in LAYERS])
    characters = [one.character for one in parse_phrase(PHRASES[number])]
    times = syllable_times(logits, characters, sound, model)
    found = {}
    for trap, at in TRAPS:
        if trap == number:
            start, end = ((one - sound.offset) / model.frame_seconds for one in times[at][0])
            edges = np.linspace(start, max(end, start + 3), 4).round().astype(int)
            parts = [
                layers[:, a : max(b, a + 1)].mean(axis=1)
                for a, b in zip(edges[:-1], edges[1:], strict=True)
            ]
            found[at] = np.concatenate(parts, axis=1)
    return found


def nearer(one: np.ndarray, right: list[np.ndarray], swapped: list[np.ndarray]) -> float:
    """Above 0: nearer to our reading. The difference of two cosines."""
    centre = (np.mean(right, axis=0) + np.mean(swapped, axis=0)) / 2

    def cosine(other: list[np.ndarray]) -> float:
        a, b = one - centre, np.mean(other, axis=0) - centre
        return float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))

    return cosine(right) - cosine(swapped)


def main() -> None:
    told: list[Voice] = [(system, one) for system, all_ in SPEC["voices"].items() for one in all_]
    free: list[Voice] = [
        (system, voice)
        for system in ("wavenet", "chirp3-hd", "gemini-2.5", "gemini-3.1")
        for group in ("women", "men")
        for voice in CONFIG["systems"][system][group]
    ]
    numbers = sorted({number for number, _ in TRAPS})
    known = {
        (voice, way, number): features(*voice, way, number)
        for voice in told
        for way in ("spoken", "swapped")
        for number in numbers
    }
    asked = {
        (voice, number): features(*voice, "free", number) for voice in free for number in numbers
    }

    def margin(sample: np.ndarray, layer: int, number: int, at: int, without: Voice) -> float:
        examples = [
            [known[one, way, number][at][layer] for one in told if one != without]
            for way in ("spoken", "swapped")
        ]
        return nearer(sample[layer], *examples)

    def tested(layer: int) -> list[tuple[Voice, str, int, int, bool]]:
        return [
            (
                voice, way, number, at,
                (margin(known[voice, way, number][at], layer, number, at, voice) > 0)
                == (way == "spoken"),
            )
            for voice in told
            for way in ("spoken", "swapped")
            for number, at in TRAPS
        ]  # fmt: skip

    right = {one: sum(row[-1] for row in tested(at)) for at, one in enumerate(LAYERS)}
    layer = max(range(len(LAYERS)), key=lambda at: right[LAYERS[at]])
    failed = [row[:-1] for row in tested(layer) if not row[-1]]
    ours, table = 0, {}
    for number, at in TRAPS:
        target = parse_phrase(PHRASES[number])[at]
        margins = {
            " ".join(voice): round(margin(asked[voice, number][at], layer, number, at, voice), 2)
            for voice in free
        }
        ours += sum(one > 0 for one in margins.values())
        name = f"{PHRASES[number]}: {target.pinyin}, not {SPEC['swapped'][str(number)][str(at)]}"
        table[name] = margins
    results = {
        "told_and_sorted_right_by_layer": right,
        "of": len(told) * 2 * len(TRAPS),
        "layer": LAYERS[layer],
        "told_and_sorted_wrong": failed,
        "read_freely_as_ours": [ours, len(TRAPS) * len(free)],
        "margins_above_0_are_ours": table,
    }
    text = json.dumps(results, ensure_ascii=False, indent=1) + "\n"
    (HERE / "readings.json").write_text(text, "utf-8")
    print(text)


if __name__ == "__main__":
    main()
