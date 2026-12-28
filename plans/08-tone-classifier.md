# Plan 08: Tone classifier

**Status:** Planned. **Depends on:** [07](07-test-sets.md). **Who writes:** the owner writes the PyTorch ([how](README.md#pytorch-parts)). Runs on the Mac.

## Outcome

A small model hears which tone was said, for every syllable, and how sure it is. It is the first model of our own, and small enough to train in minutes, so that mistakes are cheap.

**Why tones first:** learners in OMPAL get 13% of tones wrong, and under 2% of consonants and of vowels.

## Data (Claude)

- AISHELL-3: a part of its 218 speakers, about 60 to begin with, aligned with our own aligner, which [won](../experiments/alignment/README.md). Speakers of the test sets stay out. Single files can be fetched, and 40 speakers are there already: [the pitch experiment](../experiments/pitch/README.md) has the code and the names. Its training part has only 29 men with more than a few sentences.
- **Its pinyin gives the tones as spoken** (checked 28 December 2026): 可以 is `ke2 yi3` 643 times and `ke3 yi3` 4 times, and 不 before a fourth tone is `bu2` in 2,304 of 2,339 cases. No rules are needed. 1,880 pairs of two third tones remain, of 737,816 syllables; some may be at pauses.
- **Mark the half third:** a third tone before a first, second, fourth or neutral one is mostly just low. It keeps the label 3, and a mark for its position, so that its errors can be counted apart.
- Per syllable: the pitch curve at 20 points with a mark for unvoiced ones, loudness, length, and the same for the syllable before and after. A few MB in one file, so that a run does not touch audio.
- **A missing or broken curve is information,** not only a gap: creaky voice is typical of the third tone, and over a third of AISHELL-3's third tones before a break have no curve. Keep these syllables, with the unvoiced points marked.
- Vary pitch height and range, because learners' voices differ from these speakers.

**The simple rule to beat:** the nearest expected shape names [61.9%](../experiments/pitch/README.md#the-baseline) of the tones of CSMSC. It fails because voices differ in range, pitch sinks along a sentence, and low falling curves are alike. The position in the sentence and the neighbours should help.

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

If it fails: look at 50 failures before changing the model. If borders or pitch are to blame, go back to the [alignment](../experiments/alignment/README.md) and the [pitch](../experiments/pitch/README.md). If not, features from a speech model (HuBERT) replace the pitch curve, which leads into Plan 09.

## Done when

The report is in the index, the owner can explain every line of the training code, and the model with its card is stored where the app can load it.
