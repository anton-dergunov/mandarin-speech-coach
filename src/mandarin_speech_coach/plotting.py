"""A picture of an ``Analysis``: the pitch of every syllable over the shape it should have."""

from pathlib import Path

import numpy as np

from mandarin_speech_coach.analysis import Analysis, TargetSyllable
from mandarin_speech_coach.errors import SpeechCoachError
from mandarin_speech_coach.pinyin import NEUTRAL_TONE, with_tone_mark

# As in Acervo, after Pleco and MDBG. Red and orange look alike to many people, so the tone is
# also written under every syllable.
_COLOURS = {1: "#B5372C", 2: "#9E5500", 3: "#3D7A1C", 4: "#2F5DAF", 5: "#5F716C"}
_INK, _SECOND_INK, _GRID = "#191919", "#666666", "#e4e4e4"
_FONTS = ["Hiragino Sans GB", "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", "DejaVu Sans"]
_LOWEST_VIEW, _HIGHEST_VIEW = -8.0, 6.0
_LABELS = 0.24
"""The part of the height above the curves that belongs to the text."""


def save_picture(analysis: Analysis, path: str | Path) -> None:
    """In the format that the ending of the file name says: PNG, SVG or PDF."""
    try:
        import matplotlib
        from matplotlib import font_manager
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch
    except ImportError as error:
        raise SpeechCoachError(
            "Pictures need matplotlib. Install it with: uv sync --extra plot"
        ) from error

    installed = {one.name for one in font_manager.fontManager.ttflist}
    fonts = [one for one in _FONTS if one in installed]
    known = [one for one in analysis.pitch.semitones if one is not None]
    lowest = min([_LOWEST_VIEW, *(one - 1 for one in known)])
    highest = max([_HIGHEST_VIEW, *(one + 0.5 for one in known)])
    highest += (highest - lowest) * _LABELS / (1 - _LABELS)
    first, last = analysis.target[0].start, analysis.target[-1].end

    # Hiragino has only light and bold characters, and matplotlib would warn on every text.
    with matplotlib.rc_context(
        {"font.sans-serif": fonts, "font.weight": 300, "axes.unicode_minus": False}
    ):
        figure = Figure(figsize=(max(7.0, 1.25 * len(analysis.target) + 1), 4.6), dpi=150)
        FigureCanvasAgg(figure)
        axes = figure.add_subplot()
        axes.set_xlim(first - 0.03, last + 0.03)
        axes.set_ylim(lowest, highest)
        axes.axhline(0, color=_GRID, linewidth=1, zorder=0)
        for one in analysis.target:
            _draw(axes, one, lowest, highest)

        axes.set_yticks(np.arange(5 * np.ceil(lowest / 5), highest * (1 - _LABELS), 5))
        axes.set_ylabel("semitones around the median of the voice", color=_SECOND_INK, fontsize=9)
        axes.set_xlabel("seconds", color=_SECOND_INK, fontsize=9)
        axes.tick_params(colors=_SECOND_INK, labelsize=8, length=0)
        for name, spine in axes.spines.items():
            spine.set_visible(name == "bottom")
            spine.set_color(_GRID)
        figure.legend(
            handles=[
                Line2D([], [], color=_INK, linewidth=2, label="said"),
                Patch(color=_INK, alpha=0.18, linewidth=0, label="usual for native speakers"),
            ],
            loc="upper right",
            ncols=2,
            frameon=False,
            fontsize=8,
            labelcolor=_SECOND_INK,
        )
        figure.tight_layout(rect=(0, 0, 1, 0.95))
        try:
            figure.savefig(path)
        except (OSError, ValueError) as error:
            raise SpeechCoachError(f"Cannot write the picture {path}: {error}") from error


def _draw(axes, one: TargetSyllable, lowest: float, highest: float) -> None:  # type: ignore[no-untyped-def]
    tone = one.melody.tone
    colour = _COLOURS[tone]
    middle = (one.start + one.end) / 2
    said, shape = one.melody.said, one.melody.expected
    axes.axvline(one.start, color=_GRID, linewidth=1, zorder=0)
    axes.axvline(one.end, color=_GRID, linewidth=1, zorder=0)

    # The expected shape has no length of its own: it takes that of the final that was said.
    usual, spread = np.array(shape.points), np.array(shape.spread)
    times = np.linspace(said.start, said.end, usual.size)
    axes.fill_between(
        times, usual - spread, usual + spread, color=colour, alpha=0.18, linewidth=0, zorder=1
    )
    if said.points is None:
        axes.text(
            middle,
            lowest + 0.4,
            f"no curve:\n{said.reason}",
            ha="center",
            va="bottom",
            fontsize=7,
            color=_SECOND_INK,
        )
    else:
        points = [np.nan if point is None else point for point in said.points]
        axes.plot(times, points, color=colour, linewidth=2, solid_capstyle="round", zorder=3)

    name = "neutral" if tone == NEUTRAL_TONE else str(tone)
    if one.written[-1] != str(tone):
        name = f"{one.written[-1]}→{name}"
    elif tone != NEUTRAL_TONE:
        name = f"tone {name}"
    room = highest - lowest
    for height, text, size, ink in (
        (0.99, one.character, 17, _INK),
        (0.90, with_tone_mark(one.written), 10, _INK),
        (0.845, name, 7.5, _SECOND_INK),
    ):
        axes.text(
            middle, lowest + height * room, text, ha="center", va="top", fontsize=size, color=ink
        )
