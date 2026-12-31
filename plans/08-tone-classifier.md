# Plan 08: Tone classifier

**Status:** In progress: the data is ready, the exercises are next. **Depends on:** nothing open. **Who writes:** the owner writes the PyTorch ([how](README.md#pytorch-parts)). Runs on the Mac.

## Outcome

A small model hears which tone was said, for every syllable, and how sure it is. It is the first model of our own, and small enough to train in minutes, so that mistakes are cheap.

**Why tones first:** learners in OMPAL get 13% of tones wrong, and under 2% of consonants and of vowels.

## Data (Claude)

**Done** on 30 December 2026: [`experiments/tone-classifier`](../experiments/tone-classifier/README.md) has the numbers and says how to load it. Varying the pitch is left to the training code.

- AISHELL-3: a part of its 218 speakers, about 60 to begin with, aligned with our own aligner, which [won](../experiments/alignment/README.md). The 25 speakers in [`reserved.json`](../experiments/test-sets/reserved.json) stay out: they are for tests. Single files can be fetched, and 40 speakers are there already: [the pitch experiment](../experiments/pitch/README.md) has the code and the names. Its training part has only 29 men with more than a few sentences.
- **Its pinyin gives the tones as spoken** (checked 28 December 2026): 可以 is `ke2 yi3` 643 times and `ke3 yi3` 4 times, and 不 before a fourth tone is `bu2` in 2,304 of 2,339 cases. No rules are needed. 1,880 pairs of two third tones remain, of 737,816 syllables; some may be at pauses.
- **Mark the half third:** a third tone before a first, second, fourth or neutral one is mostly just low. It keeps the label 3, and a mark for its position, so that its errors can be counted apart.
- Per syllable: the pitch curve at 20 points with a mark for unvoiced ones, loudness, length, and the same for the syllable before and after. A few MB in one file, so that a run does not touch audio.
- **A missing or broken curve is information,** not only a gap: creaky voice is typical of the third tone, and over a third of AISHELL-3's third tones before a break have no curve. Keep these syllables, with the unvoiced points marked.
- Vary pitch height and range, because learners' voices differ from these speakers.

**The simple rule to beat:** the nearest expected shape names [61.9%](../experiments/pitch/README.md#the-baseline) of the tones of CSMSC, and [51.6%](../experiments/tone-classifier/README.md#the-numbers-to-beat) of those of our ten validation speakers. It fails because voices differ in range, pitch sinks along a sentence, and low falling curves are alike. The position in the sentence and the neighbours should help.

## Exercises (the owner)

In [`notebooks/`](../notebooks), which begin with [the data](../notebooks/00-tones-data.ipynb). Each has a task card and a small test.

1. **A linear model** on the curve, first by hand with tensors only. The loss should start near ln 5 ≈ 1.61, and the model beat always guessing the most frequent tone.
2. **`Dataset` and batches** of whole sentences, with padding and masks.
3. **The training loop:** optimizer, validation, early stopping, saving the best. First **learn 32 examples by heart**; if that fails, there is a bug.
4. **A small network:** convolution over the curve, then a GRU over the syllables of the phrase.
5. **Class weights or not?** Neutral and third tones are rarer. Try both and look at the confusion matrix, not only at accuracy.
6. **Calibration:** when it says 80%, is it right 80% of the time? Temperature scaling.
7. **What helps?** Without neighbours, without loudness, without length, on Hertz instead of semitones.

## Report

`experiments/tone-classifier/`: confusion matrix on native test speakers (second against third tone is the interesting cell, apart for third tones inside a phrase and at its end), the exercise-7 table with three random seeds each, and the numbers of the [test sets](../experiments/test-sets/README.md): learners, and native speech read and at normal speed. For that, `save_scores` in [`tones_data.py`](../experiments/tone-classifier/tones_data.py) writes the file of scores.

## The rule

*Changed on 29 December 2026, after the baselines on the development half and before anyone looked at the test half.*

It goes into the app if, on OMPAL's test half, it finds more wrong tones than [`goodness`](../experiments/test-sets/README.md), our best baseline that may be used in an app: the interval of the difference must lie above zero. Both are measured **on the cases in which two teachers agree, at the false alarms of the third.** The first version of this rule had two flaws:

- It took the cases in which all three teachers agree. They hold so few mistakes that only a gain of about 10 points would show. The others show 5 to 10.
- Its goal of 57% was measured on other cases than the classifier would have been.

**To beat:** `goodness` finds 42% on the test half and 34% on the development half. **Goal:** one teacher, on the same cases: 57% and 59%. **Beside it:** `snu-nia-12`, which has no licence and cannot be used, but shows what is possible: 45% and 43%. High accuracy on native speakers alone decides nothing: learners' mistakes lie *between* the tones.

All choices are made on the development half. The command records every look at the test half, so one look per finished model.

**Fluent speech must not pay for it.** At normal speed 22% (RAMC) and 30% (YouTube) of the syllables have no pitch curve. Report false alarms there beside those of `goodness`, 5%, and count "no answer" apart.

**Watch the low third tone.** [ChineseTutor](../docs/similar-projects.md#closest-to-our-goal) found that its model hears a third tone inside a phrase as a second, even from a synthesizer, and had to accept both. That hides a real mistake. Ours should not need this: if native third tones inside a phrase are called second more often than 5 in 100, find the cause before the model goes into the app.

If it fails: look at 50 failures before changing the model. If borders or pitch are to blame, go back to the [alignment](../experiments/alignment/README.md) and the [pitch](../experiments/pitch/README.md). If not, features from a speech model (HuBERT) replace the pitch curve, which leads into Plan 09.

## Done when

The report is in the index, the owner can explain every line of the training code, and the model with its card is stored where the app can load it.
