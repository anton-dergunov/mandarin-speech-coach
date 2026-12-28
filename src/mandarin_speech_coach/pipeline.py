"""From a recording and a phrase to an ``Analysis``."""

from dataclasses import asdict
from pathlib import Path

from mandarin_speech_coach import audio
from mandarin_speech_coach.acoustic import AcousticModel, baseline
from mandarin_speech_coach.alignment import align, best_path, widen
from mandarin_speech_coach.analysis import Analysis, Model, TargetSyllable
from mandarin_speech_coach.difference import compare
from mandarin_speech_coach.phrase import parse_phrase, require_known
from mandarin_speech_coach.pinyin import is_chinese
from mandarin_speech_coach.tones import say


def analyze(
    recording: str | Path | bytes,
    phrase: str,
    model: AcousticModel | None = None,
    tones: str | None = None,
) -> Analysis:
    """Compare a recording, given as a path or as the bytes of a file, with the target phrase.

    ``tones`` states the expected ones by hand, a digit for each syllable.
    """
    # The quick checks come first: a typing mistake should not wait for the model.
    expected = parse_phrase(phrase, tones)
    sound = audio.load(recording)
    model = model or baseline()
    require_known(expected, frozenset(model.vocabulary))

    log_probabilities = model.log_probabilities(sound.samples)

    spikes = align(
        log_probabilities, [model.vocabulary[one.character] for one in expected], model.blank
    )
    frame = model.frame_seconds
    times = widen(
        [(one.start * frame, one.end * frame) for one in spikes],
        sound.silences,
        sound.samples.size / audio.SAMPLE_RATE,
    )
    target = tuple(
        TargetSyllable(
            **asdict(one),
            start=round(sound.offset + start, 3),
            end=round(sound.offset + end, 3),
            confidence=round(spike.confidence, 3),
        )
        for one, spike, (start, end) in zip(expected, spikes, times, strict=True)
    )

    characters = {token: character for character, token in model.vocabulary.items()}
    written = (characters[token] for token in best_path(log_probabilities, model.blank))
    pairs, heard = compare(expected, say("".join(one for one in written if is_chinese(one))))

    return Analysis(
        phrase=phrase,
        target=target,
        heard=tuple(heard),
        pairs=tuple(pairs),
        duration=round(sound.duration, 3),
        model=Model(model.name, model.revision),
    )
