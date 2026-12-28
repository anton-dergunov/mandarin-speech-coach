"""The command ``speech-coach``."""

import argparse
import sys
import unicodedata
from collections.abc import Sequence

from mandarin_speech_coach.analysis import Analysis
from mandarin_speech_coach.errors import SpeechCoachError
from mandarin_speech_coach.pinyin import Syllable, with_tone_mark
from mandarin_speech_coach.pipeline import analyze


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="speech-coach", description="How close was a spoken Mandarin phrase to the target?"
    )
    commands = parser.add_subparsers(required=True, metavar="command")
    command = commands.add_parser("analyze", help="compare a recording with a phrase")
    command.add_argument("recording", help="WAV, MP3, WebM, MP4, Ogg or FLAC, up to 30 seconds")
    command.add_argument("phrase", help="what should have been said, in Chinese characters")
    command.add_argument("--json", action="store_true", help="print the whole result as JSON")
    options = parser.parse_args(arguments)

    try:
        analysis = analyze(options.recording, options.phrase)
    except SpeechCoachError as error:
        print(error, file=sys.stderr)
        return 1
    print(analysis.to_json(indent=2) if options.json else table(analysis))
    return 0


def table(analysis: Analysis) -> str:
    rows = [("target", "heard", "seconds", "sure", "")]
    for pair in analysis.pairs:
        heard = "–" if pair.heard is None else _shown(analysis.heard[pair.heard])
        if pair.target is None:
            rows.append(("–", heard, "", "", "added"))
            continue
        target = analysis.target[pair.target]
        difference = "missing" if pair.heard is None else ", ".join(pair.wrong)
        seconds = f"{target.start:.2f}–{target.end:.2f}"
        rows.append((_shown(target), heard, seconds, f"{target.confidence:.0%}", difference))

    widths = [max(map(_width, column)) for column in zip(*rows, strict=True)]
    return "\n".join(
        "  ".join(
            cell + " " * (width - _width(cell)) for cell, width in zip(row, widths, strict=True)
        ).rstrip()
        for row in rows
    )


def _shown(syllable: Syllable) -> str:
    return f"{syllable.character} {with_tone_mark(syllable.pinyin)}"


def _width(text: str) -> int:
    """In columns of a terminal, where a Chinese character takes two."""
    return sum(2 if unicodedata.east_asian_width(one) in "WF" else 1 for one in text)
