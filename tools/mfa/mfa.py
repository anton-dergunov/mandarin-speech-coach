"""Times of syllables and sounds from the Montreal Forced Aligner, which runs in Docker.

uv run python tools/mfa/mfa.py recordings/ textgrids/
"""

import argparse
import shutil
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from mandarin_speech_coach import audio
from mandarin_speech_coach.phrase import parse_phrase

IMAGE = "speech-coach-mfa:3.4.5"
STAGING = Path(__file__).parents[2] / "data" / "mfa"
"""Colima shares only the home folder with Docker; a system temporary folder would look empty."""

GLIDES = frozenset("jwɥ")
_VOWELS = frozenset("aeiouyə")
_SYLLABIC = "\u0329"


@dataclass(frozen=True)
class Interval:
    label: str
    start: float
    end: float


@dataclass(frozen=True)
class AlignedSyllable:
    pinyin: str
    """As in ``syllables.dict``: ``lv4`` for lǜ."""
    start: float
    end: float
    phones: tuple[Interval, ...]


def align(recordings: Path, output: Path, jobs: int = 3) -> None:
    """Align every ``<speaker>/<name>.wav`` with the phrase in ``<name>.txt`` beside it.

    All files go into one start of the program, because starting is the slow part. It adapts to
    each speaker, so the folders matter.
    """
    files = sorted(recordings.glob("*/*.wav"))
    if not files:
        raise SystemExit(f"No recordings: {recordings}/<speaker>/<name>.wav")
    STAGING.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STAGING) as folder:
        stage = Path(folder)
        for file in files:
            target = stage / "in" / file.parent.name / file.name
            target.parent.mkdir(parents=True, exist_ok=True)
            write_wave(target, with_faint_noise(audio.decode(file.read_bytes())))
            phrase = file.with_suffix(".txt").read_text(encoding="utf-8").strip()
            target.with_suffix(".lab").write_text(as_words(phrase), encoding="utf-8")
        (stage / "out").mkdir()
        for path in (stage, stage / "out"):
            path.chmod(0o777)  # the program runs as a user of its own
        command = ["docker", "run", "--rm", "--platform", "linux/amd64", "-v", f"{stage}:/data"]
        options = ["--config_path", "/mfa/align.yaml", "--no_tokenization", "--clean", "--use_mp"]
        options += ["-j", str(jobs)]
        models = ["/mfa/syllables.dict", "/mfa/mandarin_mfa.zip"]
        subprocess.run(
            [*command, IMAGE, "align", *options, "/data/in", *models, "/data/out"], check=True
        )
        lost = [
            f"{file.parent.name}/{file.stem}"
            for file in files
            if not (stage / "out" / file.parent.name / f"{file.stem}.TextGrid").exists()
        ]
        if lost:
            raise SystemExit(f"MFA gave no times for {len(lost)} files: {', '.join(lost[:10])}")
        # Its table of quality differs from run to run, unlike the times.
        table = shutil.ignore_patterns("*.csv")
        shutil.copytree(stage / "out", output, ignore=table, dirs_exist_ok=True)


def with_faint_noise(samples: np.ndarray) -> np.ndarray:
    """One step of a 16-bit recording. Perfect digital silence would give log(0), and MFA then
    leaves out all files of that speaker without a word."""
    return samples + np.random.default_rng(0).normal(0, 1 / 32_768, samples.size)


def as_words(phrase: str) -> str:
    """The phrase as the "words" of our dictionary: ``女的`` → ``nv3 de5``."""
    return " ".join(one.pinyin.replace("ü", "v") for one in parse_phrase(phrase))


def write_wave(path: Path, samples: np.ndarray) -> None:
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(audio.SAMPLE_RATE)
        file.writeframes((samples.clip(-1, 1) * 32_767).astype("<i2").tobytes())


def read_textgrid(text: str) -> list[AlignedSyllable]:
    """The syllables of a TextGrid as MFA writes it, without the pauses."""
    tiers: dict[str, list[Interval]] = {}
    values: list[str] = []
    for line in text.splitlines():
        key, _, value = (part.strip() for part in line.partition(" = "))
        if key == "name":
            # With several speakers in a file the names would be "speaker - words".
            tier = tiers.setdefault(value.strip('"').rpartition(" - ")[2], [])
            values = []
        elif key in ("xmin", "xmax"):
            values.append(value)
        elif key == "text":
            start, end = map(float, values[-2:])
            tier.append(Interval(value.strip('"'), start, end))
    return [
        AlignedSyllable(
            word.label,
            word.start,
            word.end,
            tuple(
                one
                for one in tiers["phones"]
                if one.label and word.start - 1e-6 <= one.start and one.end <= word.end + 1e-6
            ),
        )
        for word in tiers["words"]
        if word.label
    ]


def has_initial(phones: list[str]) -> bool:
    """Whether the first sound is an initial. A glide and a glottal stop belong to the final."""
    first = phones[0]
    return (
        first != "ʔ" and first not in GLIDES and first[0] not in _VOWELS and not is_syllabic(first)
    )


def is_syllabic(phone: str) -> bool:
    """A consonant that is the vowel of its syllable, as in ``shi``."""
    return _SYLLABIC in phone


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("recordings", type=Path, help="<speaker>/<name>.wav with <name>.txt")
    parser.add_argument("output", type=Path, help="gets <speaker>/<name>.TextGrid")
    parser.add_argument("--jobs", type=int, default=3)
    arguments = parser.parse_args()
    align(arguments.recordings, arguments.output, arguments.jobs)


if __name__ == "__main__":
    main()
