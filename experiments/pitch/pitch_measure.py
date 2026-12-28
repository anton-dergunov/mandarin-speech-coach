"""Another extractor, artificial voices, average shapes, and the nearest one. No files here."""

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from sounds import silence, voice

from mandarin_speech_coach import pitch, shapes
from mandarin_speech_coach.audio import SAMPLE_RATE

TONES = (1, 2, 3, 4, 5)


def praat(samples: np.ndarray) -> pitch.Track:
    """Praat's autocorrelation, twice: the second time in the range of De Looze and Hirst."""
    import parselmouth

    sound = parselmouth.Sound(samples.astype(np.float64), SAMPLE_RATE)

    def track(lowest: float, highest: float) -> pitch.Track:
        found = sound.to_pitch_ac(time_step=0.01, pitch_floor=lowest, pitch_ceiling=highest)
        hertz = found.selected_array["frequency"]
        return pitch.Track(found.xs(), hertz, (hertz > 0).astype(float))

    first = track(pitch.LOWEST_HERTZ, pitch.HIGHEST_HERTZ)
    if not first.confidence.any():
        return first
    quartiles = np.percentile(first.hertz[first.hertz > 0], [25, 75])
    return track(0.75 * quartiles[0], 1.5 * quartiles[1])


EXTRACTORS = {"swift": pitch.extract, "praat": praat}


# ---------- artificial voices -----------------------------------------------------------------


def contour(kind: str, middle: float, seconds: float = 0.4) -> np.ndarray:
    """Hertz at every sample, in the ranges of real tones."""
    share = np.linspace(0, 1, round(seconds * SAMPLE_RATE))
    semitones = {
        "level": 4 + 0 * share,
        "rising": -3 + 7 * share**1.5,
        "falling": 5 - 10 * share,
        "dipping": -3 - 4 * np.sin(np.pi * share) + 4 * share**2,
        "low and creaky": -5 - 2 * np.sin(np.pi * share),
    }[kind]
    return middle * 2 ** (semitones / 12)


def artificial(extractor: str, config: Mapping[str, Any], seed: int) -> list[dict[str, Any]]:
    """How many frames get the pitch that was set, and how many of the silent ones get none."""
    noise = np.random.default_rng(seed)
    rows = []
    for middle in config["voices_hertz"]:
        # The other tones around it let the extractor find the speaker's range, as in a phrase.
        frame = [contour(kind, middle) for kind in ("level", "falling")]
        for kind in config["contours"]:
            truth = contour(kind, middle)
            creaky = 0.5 if "creaky" in kind else 0.0
            gap = silence(0.15)
            parts = [gap, voice(frame[0]), gap, voice(truth, creaky=creaky), gap, voice(frame[1])]
            sound = np.concatenate([*parts, gap])
            start = sum(one.size for one in parts[:3])
            for quieter in config["noise_db_below_the_voice"]:
                loudness = np.sqrt(np.mean(parts[3] ** 2)) * 10 ** (-quieter / 20)
                noisy = sound + noise.normal(0, loudness, sound.size).astype(np.float32)
                track = EXTRACTORS[extractor](noisy)
                speaker = pitch.measure_voice([track])
                assert speaker is not None
                hertz = speaker.median * 2 ** (pitch.clean(track, speaker) / 12)
                at = np.round(track.times * SAMPLE_RATE).astype(int) - start
                # 20 ms at both ends are half silence.
                inside = (at >= 320) & (at < truth.size - 320)
                error = np.abs(12 * np.log2(hertz[inside] / truth[at[inside]]))
                rows.append(
                    {
                        "middle": middle,
                        "contour": kind,
                        "noise_db": -quieter,
                        "frames": int(inside.sum()),
                        "voiced": int((~np.isnan(error)).sum()),
                        "hits": int((error <= 0.5).sum()),
                    }
                )
    return rows


# ---------- shapes ----------------------------------------------------------------------------


def average_shapes(rows: Sequence[Mapping[str, Any]], needed: int) -> dict[str, dict[str, Any]]:
    """``rows`` have the tone, the tones around it and 20 points. Rare combinations are left out."""
    groups: dict[str, list[Any]] = {}
    for row in rows:
        left, right = (
            shapes.NOTHING if one is None else str(one) for one in (row["before"], row["after"])
        )
        for before in (left, shapes.ANY):
            for after in (right, shapes.ANY):
                groups.setdefault(shapes.key(row["tone"], before, after), []).append(row["points"])
    result = {}
    for name, found in sorted(groups.items()):
        if len(found) < needed and name.count(shapes.ANY) < 2:
            continue
        points = np.array(found, dtype=float)
        result[name] = {
            "examples": len(found),
            "points": [round(float(one), 2) for one in np.nanmean(points, axis=0)],
            "spread": [round(float(one), 2) for one in np.nanstd(points, axis=0)],
        }
    return result


def as_table(found: Mapping[str, Mapping[str, Any]]) -> dict[str, shapes.Shape]:
    return {
        name: shapes.Shape(tuple(one["points"]), tuple(one["spread"]))
        for name, one in found.items()
    }


def nearest(
    rows: Sequence[Mapping[str, Any]], table: Mapping[str, shapes.Shape], by: str = "both"
) -> list[int]:
    """For every row the tone whose shape between these neighbours is the closest.

    ``by``: ``height``, ``shape``, ``both``; ``warped`` for time warping of the whole curve, and
    ``both, shape warped`` for warping after the height is removed.
    """
    points = np.array([row["points"] for row in rows], dtype=float)
    wanted = np.array(
        [
            [shapes.pick(table, tone, row["before"], row["after"]).points for tone in TONES]
            for row in rows
        ]
    )
    if by == "warped":
        costs = _warped(points[:, None], wanted)
    else:
        apart = points[:, None] - wanted
        height = np.nanmean(apart, axis=2)
        if by == "both, shape warped":
            shape = _warped(points[:, None] - height[..., None], wanted) / np.sqrt(pitch.POINTS)
            by = "both"
        else:
            shape = np.sqrt(np.nanmean((apart - height[..., None]) ** 2, axis=2))
        costs = {"height": np.abs(height), "shape": shape, "both": np.hypot(height, shape)}[by]
    return [TONES[one] for one in costs.argmin(axis=1)]


def _warped(points: np.ndarray, wanted: np.ndarray, window: int = 3) -> np.ndarray:
    """Dynamic time warping, at most 3 of the 20 points early or late, for all rows at once."""
    size = pitch.POINTS
    apart = (points[..., :, None] - wanted[..., None, :]) ** 2
    apart = np.where(np.isnan(apart), 0, apart)
    best = np.full((*wanted.shape[:2], size + 1, size + 1), np.inf)
    best[..., 0, 0] = 0
    for one in range(1, size + 1):
        for other in range(max(1, one - window), min(size, one + window) + 1):
            before = np.minimum(best[..., one - 1, other - 1], best[..., one - 1, other])
            before = np.minimum(before, best[..., one, other - 1])
            best[..., one, other] = before + apart[..., one - 1, other - 1]
    return np.sqrt(best[..., size, size])


def share(rows: Sequence[Mapping[str, Any]], answers: Sequence[int]) -> float:
    return float(np.mean([row["tone"] == one for row, one in zip(rows, answers, strict=True)]))


def interval(rows: Sequence[Mapping[str, Any]], answers: Sequence[int], seed: int) -> list[float]:
    """95% interval of the share. Whole sentences are drawn."""
    names = {one: number for number, one in enumerate(dict.fromkeys(row["id"] for row in rows))}
    right, size = np.zeros(len(names)), np.zeros(len(names))
    for row, answer in zip(rows, answers, strict=True):
        right[names[row["id"]]] += row["tone"] == answer
        size[names[row["id"]]] += 1
    drawn = np.random.default_rng(seed).integers(0, size.size, (2000, size.size))
    shares = right[drawn].sum(axis=1) / size[drawn].sum(axis=1)
    return [round(float(one), 4) for one in np.percentile(shares, [2.5, 97.5])]
