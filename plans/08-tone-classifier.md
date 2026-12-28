# Plan 08: Tone classifier

**Status:** Planned. **Depends on:** [07](07-test-sets.md). **Who writes:** the owner writes the PyTorch ([how](README.md#pytorch-parts)). Runs on the Mac.

## Outcome

A small model hears which tone was said, for every syllable, and how sure it is. It is the first model of our own, and small enough to train in minutes, so that mistakes are cheap.

**Why tones first:** learners in OMPAL get 13% of tones wrong, and under 2% of consonants and of vowels.

## Data (Claude)

- AISHELL-3: a part of its 218 speakers, about 60 to begin with, aligned with our own aligner, which [won](../experiments/alignment/README.md). Speakers of the test sets stay out.
- **Which tones does its pinyin give, dictionary or spoken?** Check on pairs of third tones before anything else. If dictionary tones, apply [our rules](../docs/tones-and-pitch.md#how-to-know-which-tones-are-expected) and leave out syllables with more than one accepted answer.
- **Mark the half third:** a third tone before a first, second, fourth or neutral one is mostly just low. It keeps the label 3, and a mark for its position, so that its errors can be counted apart.
- Per syllable: the pitch curve at 20 points with a mark for unvoiced ones, loudness, length, and the same for the syllable before and after. A few MB in one file, so that a run does not touch audio.
- Vary pitch height and range, because learners' voices differ from these speakers.

## Exercises (the owner)

Each has a task card and a small test.

1. **`Dataset` and batches,** with padding and masks for missing neighbours.
2. **A linear model** on the curve. The loss should start near ln 5 ≈ 1.61 and beat always guessing the most frequent tone.
3. **The training loop:** optimizer, validation, early stopping, saving the best. First **learn 32 examples by heart**; if that fails, there is a bug.
4. **A small network:** convolution over the curve, then a GRU over the syllables of the phrase.
5. **Class weights or not?** Neutral and third tones are rarer. Try both and look at the confusion matrix, not only at accuracy.
6. **Calibration:** when it says 80%, is it right 80% of the time? Temperature scaling.
7. **What helps?** Without neighbours, without loudness, without length, on Hertz instead of semitones.

## Report

`experiments/tone-classifier/`: confusion matrix on native test speakers (second against third tone is the interesting cell, apart for third tones inside a phrase and at its end), the exercise-7 table with three random seeds each, and the numbers of Plan 07 on learners.

## The rule

It goes into the app if on OMPAL's test half it finds clearly more wrong tones than the best baseline at 5% false alarms (interval of the difference above zero). **Goal:** one teacher, 57%. High accuracy on native speakers alone decides nothing: learners' mistakes lie *between* the tones.

**Watch the low third tone.** [ChineseTutor](../docs/similar-projects.md#closest-to-our-goal) found that its model hears a third tone inside a phrase as a second, even from a synthesizer, and had to accept both. That hides a real mistake. Ours should not need this: if native third tones inside a phrase are called second more often than 5 in 100, find the cause before the model goes into the app.

If it fails: look at 50 failures before changing the model. If borders or pitch are to blame, go back to the [alignment](../experiments/alignment/README.md) and Plan 04. If not, features from a speech model (HuBERT) replace the pitch curve, which leads into Plan 09.

## Done when

The report is in the index, the owner can explain every line of the training code, and the model with its card is stored where the app can load it.
