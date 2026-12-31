# Tone classifier

**Status:** the data is ready, 30 December 2026. There is no model yet: that is [Plan 08](../../plans/08-tone-classifier.md), written in [`notebooks/`](../../notebooks).

A model that hears which tone was said, from a few numbers per syllable. This page describes what it learns from and what it has to beat. [`00-tones-data.ipynb`](../../notebooks/00-tones-data.ipynb) shows the same in pictures.

## The parts

| Part | Speakers | Sentences | Syllables | For |
| --- | ---: | ---: | ---: | --- |
| `train` | 24 men, 26 women | 6,000 | 69,986 | Learning |
| `validation` | 5 men, 5 women | 1,200 | 14,749 | Every choice |
| `aishell-3` | 6 men, 19 women | 500 | 5,831 | The report on native speakers |
| `learners-development` | 23 | 865 | 9,605 | Every choice about learners |
| `learners-test` | 23 | 822 | 9,019 | **One look at a finished model** |
| `csmsc`, `ompal-natives`, `ramc`, `youtube` | – | 826 | 10,440 | False alarms on native speech |

- **No speaker is in two parts.** All 29 men of AISHELL-3's training part with enough sentences are used.
- **The validation speakers are all new.** The other 40 made the [average shapes](../pitch/README.md#method), so the simple rule would look too good on them.
- **Sentences hardly repeat:** 0.2% of the validation sentences were also read by a training speaker.
- Tones in training: 21%, 24%, 16%, 34%, and 6% neutral. Of the 11,198 third tones, 10,045 are half ones.
- The rules in [`config.json`](config.json) were written before any result.

## What the model sees

One function makes it for training, for the test sets and later for the app: [`features.py`](../../src/mandarin_speech_coach/features.py).

| | |
| --- | --- |
| `curves` | 20 points of the pitch inside the final, in semitones above the speaker's median. NaN where the voice breaks off |
| `voiced` | The share of the final that has a voice |
| `loudness` | Decibels above the middle syllable of the sentence |
| `seconds` | The length of the syllable |

The other fields (tone, sounds, position, break, speaker) are described in [`tones_data.py`](tones_data.py).

```python
from tones_data import load, save_scores

train = load("train")
train.curves.shape  # (69986, 20)
save_scores("my-model", [(speech, probabilities), ...])  # then: sets_run.py score my-model
```

**A syllable without a curve stays in:** 5.6% in training, 12% of the third tones, and 37% of those before a break.

## The numbers to beat

On the ten validation speakers. A syllable without a curve gets the most frequent tone.

| | Named right | 1 | 2 | 3 | 4 | neutral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Always the fourth tone | 34.6% | 0% | 0% | 0% | 100% | 0% |
| Nearest average shape, by shape | 48.7% (47.7 to 49.6) | 64% | 54% | 32% | 46% | 29% |
| **Nearest average shape, by height and shape** | **51.6%** (50.7 to 52.5) | 65% | 52% | 47% | 50% | 26% |

- **Lower than the 61.9% on CSMSC,** a single trained studio speaker. Here are ten ordinary readers, and syllables without a curve count.
- The rule knows the labelled tones of the neighbours. A model that hears only the sound does not.
- The intervals (95%) draw sentences, not speakers, so for a new voice they are too narrow.

## Checked

- The nearest-shape scores computed from `test-sets.npz` equal the stored ones of the [test sets](../test-sets/README.md) for all 34,895 syllables, with the tone rules of that day. The rules changed on 30 December, which moves 85 of them.
- The same rule, sent through `save_scores` and `sets_run.py`, finds 41% of the clear mistakes on the development half, as recorded there.
- A quick linear fit on the curve alone, not kept, named 66% of the validation tones. So the files can be learned from, and a model below that has a fault.

## Limitations

- **Everybody reads aloud,** and nobody is a learner.
- **Breaks are not the same everywhere.** AISHELL-3's training part marks the ones that were heard. The app and the test sets know only punctuation, and `aishell-3` nothing at all. The gap between two syllables (`start`, `seconds`) is measured in the same way for all.
- The speaker's median comes from 120 sentences. In the app it may come from one phrase, which moves the curves by 0.6 semitones in the middle.
- The labels are those of the publisher (over 98% right, it says). Nobody checked them here.

## Reproduce

Needs the data of the [pitch experiment](../pitch/README.md) and, for the test sets, the stages `hear` and `pitch` of the [test sets](../test-sets/README.md). About 1.5 GB to download (12 minutes here), 11 minutes to align on an Apple M1, 1 to 2 for the rest.

```bash
R="nice -n 15 uv run --group experiments python experiments/tone-classifier/tones_run.py"   # in bash
$R fetch && $R align && $R build && $R baseline
```
