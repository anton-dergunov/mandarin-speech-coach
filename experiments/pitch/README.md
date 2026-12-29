# How well does pitch say which tone was spoken?

**Status:** complete, 28 December 2026.

**Decisions**

- **SwiftF0 extracts the pitch,** not Praat. It is better on both of our tests, and its MIT licence fits this project.
- **The final begins with the voice.** After a voiceless initial that puts 99.4% of the finals within 50 ms of the hand-checked times, against 98.5% with the usual length of each initial alone.
- **No time warping.** Height and shape are compared point by point.
- **The baseline for the tone classifier of [Plan 08](../../plans/08-tone-classifier.md) is 61.9%** (95% interval 60.3 to 63.5): so often the expected shape that comes closest is that of the labelled tone, on 300 sentences of a studio speaker.

**A curve can be shown, but this rule must not judge anyone.** It names two in five tones of a professional speaker wrongly.

## The truth

Nobody has marked the true pitch in our recordings. So there are two tests:

1. **Artificial voices,** whose pitch we set ourselves. A hit is a frame within half a semitone of it.
2. **Real speech with labelled tones.** For every syllable the curve is compared with the average curves of all five tones between the same neighbours. A hit is a syllable whose labelled tone comes closest. Each extractor is compared with average curves of its own.

The rules are in [`config.json`](config.json), written before the results. Three things were added later, but before the final run, and are marked there.

## Which extractor?

| | SwiftF0 0.3.0 | Praat, two passes |
| --- | ---: | ---: |
| Labelled tone is the nearest, 300 choosing sentences | **59.9%** (58.1 to 61.5) | 55.6% (53.9 to 57.3) |
| The same, on the syllables for which both have a curve | 59.7% | 55.7% |
| Third tones with a curve | 98.9% | 95.1% |
| Leaps of more than 6 semitones, of 1,000 syllables | 0.3 | 5.9 |
| Artificial voices: frames that hit | **94%** | 90% |
| – level, rising, falling, dipping | 100% | 100% |
| – low and creaky | 72% | 50% |
| Time for a second of sound | 3.4 ms | 1.7 ms |

Hand-checked times, and height and shape together. Noise down to 10 dB below the artificial voice made no difference to Praat and hardly any to SwiftF0.

## What was chosen for the curves

- **The speaker's range** goes down to 0.55 × the first quartile. The usual 0.75, made against Praat's octave errors, cut off real third tones: of those before a break in the choosing sentences, 81% got a curve, now all do. At 0.45 leaps become five times as frequent in AISHELL-3.
- **Time warping** gained 1.9 points on whole curves, but lost 0.3 when height and shape are kept apart, as the library does. The rule asks for 1 point.
- **The median of one phrase** is off by 0.6 semitones in the middle, compared with 60 sentences of the same speaker. For one phrase in ten it is off by 1.8, and for one short phrase (4 to 7 syllables) in ten by 2.5. So the app should remember a voice.

## The baseline

Our own times, the library's shapes, computed once.

| | CSMSC, 300 sentences | OMPAL, 76 sentences |
| --- | ---: | ---: |
| Speakers | 1, studio | 3 |
| Syllables | 4,124 | 642 |
| **Nearest by shape** | **61.9%** (60.3 to 63.5) | 38.2% (34.4 to 41.9) |
| Nearest by height and shape | 54.5% (52.9 to 56.1) | 43.2% (38.8 to 47.4) |
| Nearest by height | 40.2% | 32.5% |
| Always the most frequent tone | 30.6% | 33.0% |
| By shape, with hand-checked times | 64.8% | – |

- **Better times would gain 3 points.** The rest is the rule, not the alignment.
- **OMPAL has no labels of tones.** There the tone is the one that our rules expect, for syllables that have only one accepted tone and in which the teachers heard no mistake.
- Which of the two distances is better changes with the speaker, so 61.9% flatters the rule for ordinary voices.

By shape, on CSMSC:

| Labelled | Syllables | Named right | Mostly taken for |
| --- | ---: | ---: | --- |
| 1 | 804 | 53% | 2 (270) |
| 2 | 1,126 | 81% | 3 (109) |
| 3, inside a phrase | 643 | 68% | 4 (152) |
| 3, before a break | 84 | 71% | 4 (20) |
| 4 | 1,263 | 54% | 3 (348) |
| neutral | 204 | 22% | 3 (56) |

Only 9 of the 643 third tones inside a phrase came out as second.

## Why it fails

20 sentences with failures, drawn at random, were looked at as pictures. No linguist saw them, but in nearly all of them the curve moves as its tone should. The comparison is what fails:

- **Speakers differ in how far their voice moves.** The studio speaker's curves reach far beyond the average ones, so a deep third tone is as near to a fourth.
- **Pitch sinks along a sentence.** On the choosing sentences, the first three syllables lie 1.5 semitones above the expected height, those after the fifteenth 1.2 below.
- **Low, falling curves are alike:** a third tone, a fourth late in the sentence, and a neutral one.

A classifier can learn all three from the neighbours and the position. That is what Plan 08 is for.

Two examples from OMPAL (CC BY 4.0). In the first, the speaker begins low and gets higher at 教室. In the second, 找 and 好 have no curve.

![他就不让我进教室了](pictures/ompal-00100309.png)
![我赶快找到一个空座位坐好](pictures/ompal-00100318.png)

## Looked at afterwards

**A third tone before a break often does not rise again.** Of the 40 speakers of AISHELL-3, only 8% of 251 such syllables end more than a semitone above their lowest point. The studio speaker does it in 31% of 106 choosing and in 60% of 84 final cases, a difference that we cannot explain. All of it is read speech, and in AISHELL-3 a third of these syllables have no curve, probably because the voice creaks. **So the expected shape of a last third tone only falls, although the full one from the textbook is just as right.**

**Creaky and quiet voices lose curves.** In OMPAL, 147 of 833 syllables have none:

| Speaker | Median pitch | Without a curve | Of the third tones | With Praat |
| --- | ---: | ---: | ---: | ---: |
| 001001 | 193 Hz | 9 of 158 | 19% | 10 |
| 001002 | 94 Hz | 94 of 345 | 54% | 87 |
| 001003 | 244 Hz | 44 of 330 | 19% | 29 |

Praat does not solve it. OMPAL's learners [lose 8%](../test-sets/README.md#syllables-without-a-pitch-curve) of the curves. A missing curve in a third tone is no sign of a mistake.

## Limitations

- **The studio speaker and the 40 others read aloud.** Learners and free speech were not tested.
- The baseline knows the labelled tones of the neighbours. The app knows only the expected ones.
- The artificial creaky voice is a simple one: every second pulse is weaker. An ear may hear it an octave lower than we set it.
- The final sentences of CSMSC had served as reporting sentences for the [alignment](../alignment/README.md). Their pitch had not been looked at.
- The benchmark that led us to SwiftF0 was made by its author.
- The [tone rules](../spoken-tones/README.md#words-that-meet) changed after this experiment. That touches 4 of the 910 syllables of OMPAL's native speakers, and nothing else here, so it was not run again.

## Method

- **Average shapes:** 20 women and 20 men of AISHELL-3, 60 sentences each, 25,786 syllables. Every combination of tone and neighbours with at least 30 examples has a mean and a standard deviation at 20 points; rarer ones fall back to wider groups. The file is [part of the library](../../src/mandarin_speech_coach/data/shapes.json) and names the speakers, **who must stay out of later test sets**.
- **The tones of AISHELL-3 are those that were spoken.** 可以 is labelled `ke2 yi3` 643 times and `ke3 yi3` 4 times.
- **Left out of OMPAL's 82 sentences:** four with a character that the baseline model lacks, and `00100217` and `00100218`, whose scores do not fit their text.
- **Pitch in semitones** above the speaker's median, from all sentences of the speaker in the set. With one sentence alone the baseline is the same.
- **Machine.** Apple M1, 16 GB. swift-f0 0.3.0, praat-parselmouth 0.4.7. Of the copies of AISHELL-3 on Hugging Face, `AISHELL/AISHELL-3` holds only 9,802 of 63,262 training recordings; the one in `config.json` is complete.

## Reproduce

Needs the data of the [alignment experiment](../alignment/README.md) (`corpus`, `sample` and `align --system ours`) and about 750 MB more. The download takes most of the time; everything else about ten minutes.

```bash
R="uv run --group experiments python experiments/pitch/pitch_run.py"
$R fetch && $R align
$R extract --extractor swift && $R extract --extractor praat
$R shapes && $R choose && $R package
$R final        # refuses to run twice: remove "final" from results.json first
$R afterwards && $R pictures
```
