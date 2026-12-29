"""From a recording and a phrase to an ``Analysis``."""

from collections.abc import Collection, Sequence
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from mandarin_speech_coach import audio, pitch, shapes
from mandarin_speech_coach.acoustic import AcousticModel, baseline
from mandarin_speech_coach.alignment import align, best_path, widen
from mandarin_speech_coach.analysis import (
    Analysis,
    ExpectedSyllable,
    Melody,
    Model,
    Pitch,
    TargetSyllable,
)
from mandarin_speech_coach.difference import compare
from mandarin_speech_coach.phrase import PhraseSyllable, parse_phrase, require_known
from mandarin_speech_coach.pinyin import is_chinese
from mandarin_speech_coach.tones import say


def analyze(
    recording: str | Path | bytes,
    phrase: str,
    model: AcousticModel | None = None,
    tones: str | None = None,
    voice: pitch.Voice | None = None,
) -> Analysis:
    """Compare a recording, given as a path or as the bytes of a file, with the target phrase.

    ``tones`` states the expected ones by hand, a digit for each syllable. ``voice`` is the
    speaker's, measured on earlier recordings: one short phrase says little about it.
    """
    # The quick checks come first: a typing mistake should not wait for the model.
    expected = parse_phrase(phrase, tones)
    sound = audio.load(recording)
    model = model or baseline()
    require_known(expected, frozenset(model.vocabulary))

    log_probabilities = model.log_probabilities(sound.samples)
    found = syllable_times(log_probabilities, [one.character for one in expected], sound, model)
    intonation, melodies = measure_pitch(sound, expected, [times for times, _ in found], voice)
    target = tuple(
        TargetSyllable(
            **asdict(one),
            start=round(start, 3),
            end=round(end, 3),
            confidence=round(confidence, 3),
            melody=melody,
        )
        for one, ((start, end), confidence), melody in zip(expected, found, melodies, strict=True)
    )

    characters = {token: character for character, token in model.vocabulary.items()}
    written = (characters[token] for token in best_path(log_probabilities, model.blank))
    pairs, heard = compare(expected, say("".join(one for one in written if is_chinese(one))))

    return Analysis(
        phrase=phrase,
        target=target,
        heard=tuple(heard),
        pairs=tuple(pairs),
        pitch=intonation,
        duration=round(sound.duration, 3),
        model=Model(model.name, model.revision),
    )


def describe(phrase: str, vocabulary: Collection[str]) -> list[ExpectedSyllable]:
    """How a phrase should be said, before anybody has said it.

    ``vocabulary`` holds the characters that the acoustic model can write.
    """
    expected = parse_phrase(phrase)
    require_known(expected, frozenset(vocabulary))
    return [
        ExpectedSyllable(**asdict(one), expected=shapes.expected(one.spoken[0], before, after))
        for one, (before, after) in zip(expected, _neighbours(expected), strict=True)
    ]


def syllable_times(
    log_probabilities: np.ndarray,
    characters: Sequence[str],
    sound: audio.Recording,
    model: AcousticModel,
) -> list[tuple[audio.Stretch, float]]:
    """Start and end of every character in the original recording, and how sure the model is."""
    spikes = align(log_probabilities, [model.vocabulary[one] for one in characters], model.blank)
    frame = model.frame_seconds
    times = widen(
        [(one.start * frame, one.end * frame) for one in spikes],
        sound.silences,
        sound.samples.size / audio.SAMPLE_RATE,
    )
    return [
        ((sound.offset + start, sound.offset + end), spike.confidence)
        for spike, (start, end) in zip(spikes, times, strict=True)
    ]


def measure_pitch(
    sound: audio.Recording,
    expected: Sequence[PhraseSyllable],
    times: Sequence[audio.Stretch],
    voice: pitch.Voice | None,
) -> tuple[Pitch, list[Melody]]:
    """The curve of the whole recording, and for each syllable the one said and the one expected."""
    track = pitch.extract(sound.samples)
    track = replace(track, times=track.times + sound.offset)
    speaker = voice or pitch.measure_voice([track])
    semitones = (
        np.full(track.times.size, np.nan) if speaker is None else pitch.clean(track, speaker)
    )
    said = pitch.curves(track.times, semitones, times, [one.initial for one in expected])
    melodies = []
    for one, curve, (before, after) in zip(expected, said, _neighbours(expected), strict=True):
        # Any accepted tone is right: 欢 in 喜欢 may be neutral or have its first tone.
        candidates = []
        for tone in one.spoken:
            shape = shapes.expected(tone, before, after)
            candidates.append((tone, shape, pitch.distance(curve.points, shape.points)))
        tone, shape, apart = min(
            candidates, key=lambda found: found[2].total if found[2] else np.inf
        )
        curve = replace(curve, start=round(curve.start, 3), end=round(curve.end, 3))
        melodies.append(Melody(curve, tone, shape, apart))
    whole = Pitch(
        times=tuple(round(float(one), 3) for one in track.times),
        hertz=tuple(round(float(one), 1) for one in track.hertz),
        confidence=tuple(round(float(one), 2) for one in track.confidence),
        semitones=tuple(None if np.isnan(one) else round(float(one), 2) for one in semitones),
        voice=speaker,
        voice_known_before=voice is not None,
    )
    return whole, melodies


def _neighbours(expected: Sequence[PhraseSyllable]) -> list[tuple[int | None, int | None]]:
    return shapes.neighbours(
        [one.spoken[0] for one in expected], [one.break_after for one in expected]
    )
