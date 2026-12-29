"""The command ``speech-coach``."""

import argparse
import sys
import unicodedata
from collections.abc import Sequence

from mandarin_speech_coach.analysis import Analysis
from mandarin_speech_coach.errors import SpeechCoachError
from mandarin_speech_coach.pinyin import NEUTRAL_TONE, with_tone_mark
from mandarin_speech_coach.pipeline import analyze
from mandarin_speech_coach.plotting import save_picture
from mandarin_speech_coach.tones import SpokenSyllable


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="speech-coach", description="How close was a spoken Mandarin phrase to the target?"
    )
    commands = parser.add_subparsers(required=True, metavar="command")
    command = commands.add_parser("analyze", help="compare a recording with a phrase")
    command.add_argument("recording", help="WAV, MP3, WebM, MP4, Ogg or FLAC, up to 30 seconds")
    command.add_argument("phrase", help="what should have been said, in Chinese characters")
    command.add_argument(
        "--tones", help="the expected tones by hand, a digit for each syllable, 5 for neutral"
    )
    command.add_argument("--json", action="store_true", help="print the whole result as JSON")
    command.add_argument(
        "--plot", metavar="FILE", help="also draw the pitch of every syllable, as PNG, SVG or PDF"
    )
    server = commands.add_parser("serve", help="open the practice page on this computer")
    server.add_argument("--port", type=int, default=8530)
    server.set_defaults(run=_serve)
    command.set_defaults(run=_analyze)
    options = parser.parse_args(arguments)

    try:
        options.run(options)
    except SpeechCoachError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _analyze(options: argparse.Namespace) -> None:
    analysis = analyze(options.recording, options.phrase, tones=options.tones)
    if options.plot:
        save_picture(analysis, options.plot)
    print(analysis.to_json(indent=2) if options.json else table(analysis))


def _serve(options: argparse.Namespace) -> None:
    try:
        from mandarin_speech_coach.server import serve
    except ImportError as error:
        raise SpeechCoachError(
            "The practice page needs FastAPI. Install it with: uv sync --extra server"
        ) from error
    serve(options.port)


def table(analysis: Analysis) -> str:
    rows = [("target", "said as", "heard", "seconds", "sure", "")]
    for pair in analysis.pairs:
        heard = "–" if pair.heard is None else _shown(analysis.heard[pair.heard])
        if pair.target is None:
            rows.append(("–", "", heard, "", "", "added"))
            continue
        target = analysis.target[pair.target]
        difference = "missing" if pair.heard is None else ", ".join(pair.wrong)
        seconds = f"{target.start:.2f}–{target.end:.2f}"
        sure = f"{target.confidence:.0%}"
        rows.append((_shown(target), _said_as(target), heard, seconds, sure, difference))

    widths = [max(map(_width, column)) for column in zip(*rows, strict=True)]
    return "\n".join(
        "  ".join(
            cell + " " * (width - _width(cell)) for cell, width in zip(row, widths, strict=True)
        ).rstrip()
        for row in rows
    )


def _shown(syllable: SpokenSyllable) -> str:
    return f"{syllable.character} {with_tone_mark(syllable.written)}"


def _said_as(syllable: SpokenSyllable) -> str:
    """``3→2, third before third``; nothing where the dictionary's tone is the spoken one."""
    if syllable.reason is None:
        return ""
    tones = " or ".join("neutral" if one == NEUTRAL_TONE else str(one) for one in syllable.spoken)
    if syllable.written[-1] == str(syllable.spoken[0]):
        return f"{tones}, {syllable.reason}"
    return f"{syllable.tone}→{tones}, {syllable.reason}"


def _width(text: str) -> int:
    """In columns of a terminal, where a Chinese character takes two."""
    return sum(2 if unicodedata.east_asian_width(one) in "WF" else 1 for one in text)
