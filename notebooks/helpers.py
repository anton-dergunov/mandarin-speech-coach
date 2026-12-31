"""What the notebooks share: the data, and pictures of it. No PyTorch in here.

from helpers import load, draw_tones
train = load("train")
"""

import sys
from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.axes import Axes
from matplotlib.figure import Figure

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "tone-classifier"))

from tones_data import TONES, Speech, load, save_scores  # noqa: E402

__all__ = ["TONES", "Speech", "draw_phrase", "draw_syllable", "draw_tones", "load", "save_scores"]

COLOURS = {1: "#B5372C", 2: "#9E5500", 3: "#3D7A1C", 4: "#2F5DAF", 5: "#5F716C"}
"""As in the app. Some of them look alike to many people, so the tone is always written too."""
NAMES = {1: "1 high", 2: "2 rising", 3: "3 low", 4: "4 falling", 5: "5 neutral"}
INK, SECOND_INK, GRID = "#191919", "#666666", "#e4e4e4"

_installed = {one.name for one in font_manager.fontManager.ttflist}
_FONTS = ["Hiragino Sans GB", "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams.update(
    {
        "font.sans-serif": [one for one in _FONTS if one in _installed],
        "font.weight": 300,
        "axes.unicode_minus": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": GRID,
        "axes.labelcolor": SECOND_INK,
        "axes.titleweight": 300,
        "axes.labelweight": 300,
        "axes.titlecolor": INK,
        "xtick.color": SECOND_INK,
        "ytick.color": SECOND_INK,
        "figure.dpi": 110,
    }
)


def draw_syllable(speech: Speech, row: int, axes: Axes | None = None) -> Axes:
    """The 20 numbers of one syllable. Gaps are points without a voice."""
    axes = axes or plt.subplots(figsize=(4.5, 3))[1]
    tone = int(speech.tone[row])
    axes.axhline(0, color=GRID, linewidth=1, zorder=0)
    axes.plot(speech.curves[row], "o-", color=COLOURS[tone], linewidth=2, markersize=4)
    if np.isnan(speech.curves[row]).all():
        axes.text(0.5, 0.5, "no curve", transform=axes.transAxes, ha="center", color=SECOND_INK)
    axes.set(xlim=(-0.5, 19.5), ylim=(-12, 10), xlabel="point", ylabel="semitones")
    axes.set_xticks(range(0, 20, 5))
    axes.set_title(f"{speech.character[row]}, tone {NAMES[tone]}")
    return axes


def draw_tones(curves: np.ndarray, tones: np.ndarray, spread: bool = True) -> Figure:
    """The average curve of every tone, and the range that holds the middle half of them.

    ``curves`` is (rows, 20), and ``tones`` says for each row which tone it belongs to.
    """
    figure, places = plt.subplots(1, 5, figsize=(12, 2.8), sharex=True, sharey=True)
    for tone, axes in zip(TONES, places, strict=True):
        own = curves[tones == tone]
        own = own[~np.isnan(own).all(axis=1)]
        axes.axhline(0, color=GRID, linewidth=1, zorder=0)
        if len(own):
            low, high = np.nanpercentile(own, [25, 75], axis=0)
            if spread:
                axes.fill_between(range(20), low, high, color=COLOURS[tone], alpha=0.18, lw=0)
            axes.plot(np.nanmean(own, axis=0), color=COLOURS[tone], linewidth=2)
        axes.set_title(f"{NAMES[tone]}\n{len(own):,} curves", fontsize=10)
        axes.set_xlabel("point")
        axes.set_xticks(range(0, 20, 5))
    places[0].set_ylabel("semitones")
    figure.tight_layout()
    return figure


def draw_phrase(speech: Speech, sentence: int, named: Sequence[int] | None = None) -> Figure:
    """All syllables of a sentence, one after the other. Below them the tone.

    ``named``: a tone for each *row of speech*, from a model. Those that differ are marked.
    """
    rows = np.flatnonzero(speech.sentence == sentence)
    figure, axes = plt.subplots(figsize=(max(5.0, 0.8 * len(rows)), 3.2))
    axes.axhline(0, color=GRID, linewidth=1, zorder=0)
    ticks = []
    for at, row in enumerate(rows):
        tone = int(speech.tone[row])
        places = at + np.linspace(0.1, 0.9, 20)
        axes.plot(places, speech.curves[row], color=COLOURS[tone], linewidth=2)
        if np.isnan(speech.curves[row]).all():
            axes.text(at + 0.5, 0, "no\ncurve", ha="center", va="center", color=SECOND_INK, size=8)
        if speech.break_after[row] and row != rows[-1]:
            axes.axvline(at + 1, color=SECOND_INK, linewidth=1, linestyle=":")
        label = f"{speech.character[row]}\n{tone}"
        if named is not None and int(named[row]) != tone:
            label += f"\nnot {int(named[row])}"
        ticks.append(label)
    axes.set_xticks(np.arange(len(rows)) + 0.5, ticks, color=INK)
    axes.tick_params(length=0)
    axes.set(xlim=(0, len(rows)), ylabel="semitones")
    who = f"{speech.speaker[sentence]}, {speech.sex[sentence]}".rstrip(", ")
    axes.set_title(f"{who}, around {speech.median_hertz[sentence]:.0f} Hz", fontsize=10)
    figure.tight_layout()
    return figure
