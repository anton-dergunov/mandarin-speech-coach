# How good is a verdict?

**Status:** complete, 29 December 2026. One command scores any system on the same recordings, so [Plan 08](../../plans/08-tone-classifier.md) and [Plan 09](../../plans/09-pinyin-model.md) only have to write a file of scores.

**New to this?** [How a tone is judged, in simple terms](../../docs/judging.md) explains the methods and what "one teacher" means.

**Findings**

- **Without any training we find 42% of learners' wrong tones where one teacher finds 57%,** both at 4.9% false alarms. This takes the probabilities of the present model, not the characters that it writes.
- **"Heard differently" is not a verdict.** What the practice page shows notices 79% of the clear mistakes, but also marks 15% of the correct tones of learners, and 22 to 24% of those of native speakers at normal speed.
- **A ready pinyin model is ahead of ours,** clearly on the development half (+8 points, 3 to 13), not clearly on the test half (+4, −1 to +9). It has no licence, so it only shows what is possible.
- **Read speech flatters every system.** The threshold that blames 5% of the learners' correct tones blames 0.6% on read native speech and 5% on native speech at normal speed.
- **One learner's syllable in 50 had a leap of about an octave** in its pitch curve. The library now cuts it off.

## The rules, fixed first

[`config.json`](config.json) was written before any system had been scored. The main ones:

- **The headline** is the share of clear mistakes found at 5% false alarms for tones, at 1% for consonants and vowels. No answer counts as not called wrong.
- **Choices are made on the development half.** The test half is looked at once. The threshold for native speech comes from the development half too.
- **The best baseline** is the one that finds the most clear tone mistakes on the development half: `snu-nia-12`, and `goodness` among those that an app may use.
- **Leaps** need a rule in the library above 5 in 1,000 syllables. Learners have 20.

**Changed later,** after the development half and before the test half: the rule of Plan 08 now uses the cases beside a teacher. The clear ones are too few to show a gain of less than about 10 points.

## Wrong tones of learners

OMPAL, French learners, judged by three teachers. The test half: 23 learners, 822 sentences, looked at once.

| | Clear cases: found at 5% false alarms | Area under the curve | Beside a teacher: found at 4.9% |
| --- | ---: | ---: | ---: |
| **One teacher** | – | – | **57%** |
| `snu-nia-12`, writes pinyin | 56% (46 to 70) | 0.889 | 45% (39 to 51) |
| **`goodness`**: how much the present model believes in the tone | 52% (40 to 66) | 0.903 | 42% (33 to 50) |
| `goodness-character`: in the very character | 38% (29 to 48) | 0.867 | 32% |
| `shapes-both`: [expected curves](../pitch/README.md#the-baseline), height and shape | 35% (27 to 46) | 0.753 | 30% (26 to 36) |
| `shapes-shape`: shape only | 22% (15 to 29) | 0.704 | 22% |
| `difference`: heard against target, yes or no | its one point: 79% at 15% | 0.817 | – |

- **Clear cases:** all three teachers say right (6,719) or all three say wrong (383), in the sentences that every system can do.
- **Beside a teacher:** each teacher in turn against the two others, where these agree. Every system is allowed the false alarms of that teacher. This is the only fair comparison, and it has five times as many mistakes.
- **Intervals** (95%) are drawn by learner, not by syllable.
- **The development half says nearly the same:** `goodness` 50%, `snu-nia-12` 58%, `shapes-both` 41%. Its thresholds hold on the test half: 5.3% false alarms where 5% were meant.

**Where teachers disagree, the systems are unsure too.** At the same threshold `goodness` calls a tone wrong in 5% of the cases if no teacher does, 27% if one does, 44% if two do, 54% if all do.

**Learners differ.** The false alarms of `goodness` run from 0 to 12% per learner, on both halves. A threshold for everybody is unfair to some.

**With few false alarms, little is found.** At 2%, `goodness` finds 25% (17 to 34) of the clear mistakes on the development half. The limit also holds at normal speed: 2.1% on YouTube, 1.6% in RAMC. [Mira](../../docs/similar-projects.md#closest-to-our-goal) reports 16 to 30% with 1 to 3% false alarms, on other data.

## Consonants and vowels

At 1% false alarms, test half. Only 54 and 61 clear mistakes, so these are rough.

| | Consonants, clear | Beside a teacher | Vowels, clear | Beside a teacher |
| --- | ---: | ---: | ---: | ---: |
| One teacher | – | 67% | – | 65% |
| `snu-nia-12` | 61% (53 to 77) | 50% | 52% (41 to 65) | 43% |
| `goodness` | 52% (40 to 71) | 40% | 46% (28 to 62) | 32% |
| `difference`, its one point | 87% at 11% | – | 92% at 13% | – |

## Correct tones of native speakers called wrong

At the threshold that gives 5% false alarms on the development half. `difference` has no threshold.

| | Syllables | `goodness` | `snu-nia-12` | `shapes-both` | `difference` |
| --- | ---: | ---: | ---: | ---: | ---: |
| AISHELL-3, read, 25 speakers | 5,831 | 0.6% | 1.2% | 3.3% | 2.9% |
| CSMSC, read, one speaker | 4,846 | 0.7% | 1.6% | 4.4% | 7.2% |
| OMPAL, read, 3 speakers | 833 | 1.1% | 1.7% | 6.1% | 4.1% |
| **YouTube, normal speed,** 18 videos | 2,625 | 5.4% | 5.0% | 10.7% | 22.4% |
| – texts that both recognizers confirm | 934 | 3.3% | 3.8% | 9.2% | 14.6% |
| **RAMC, normal speed,** 101 speakers | 2,136 | 5.1% | 6.1% | 7.2% | 23.7% |
| – texts that both recognizers confirm | 583 | 2.7% | 5.8% | 5.8% | 15.4% |

- **The truth lies between the two lines** of each source. The confirmed phrases are also the clearly spoken ones, and the others hold some wrong texts.
- **Faster is worse** in RAMC with `goodness`: 2.5% up to 4 syllables a second, 4.0% up to 5, 6.9% up to 6, 7.8% beyond. On YouTube it is less regular.
- **Region:** in RAMC 7.2% for speakers from Hunan (43), 4.5% from Shanxi (34), 2.2% from Shandong (7) and Sichuan (10). An accent can be a real difference, so these numbers are an upper limit.
- **Third tones called second,** inside a phrase: `snu-nia-12` 4% in AISHELL-3, 2% in CSMSC, 5% on YouTube, 14% (7 to 21) in RAMC. `difference`, which names tones through characters, 1 to 2%.

## Syllables without a pitch curve

| | Without a curve | Of the third tones | With a leap, of 1,000 |
| --- | ---: | ---: | ---: |
| Learners | 7.9% | 10% | **20** |
| AISHELL-3 | 6.7% | 14% | 3 |
| CSMSC | 0.9% | 0.4% | 0.4 |
| OMPAL's natives | 18% | 29% | 3 |
| YouTube | **30%** | 28% | 8 |
| RAMC | **22%** | 28% | 2 |

- **At normal speed a quarter of the syllables have no curve,** mostly because the voice is too short. A verdict from pitch alone has nothing to say there.
- **Per learner** 0 to 20%, 7% in the middle.
- **The leaps** are mostly scraps of two frames (32 ms) at an edge, where the extractor takes a creaky voice for one an octave away. On the development half, two learners have 74 of the 184. No voice moves 9 semitones from one frame to the next, so `pitch.py` keeps only the longest piece. That costs 0.1% of the curves, and moves no result of `shapes-both` beyond its interval.

## Are the captions right?

Creators shorten what they say. So two recognizers that are not tested here, Whisper large-v3-turbo and Qwen3-ASR 1.7B, wrote down every phrase, and the texts were compared as pinyin without tones.

| | Phrases | Both confirm | Both agree on another text | Unclear |
| --- | ---: | ---: | ---: | ---: |
| YouTube | 233 | 91 | 20, corrected | 122 |
| RAMC, transcribed by hand | 200 | 62 | 8, not changed | 130 |

**"Unclear" mostly means a hard phrase, not a wrong caption:** texts written by hand pass even less often. Dropping those phrases would have cut the false alarms by 40 to 50%, which is why both numbers are shown.

The check found a mistake of ours: the first cut had taken a syllable off many phrases.

## The sets

| Set | Used | Left out |
| --- | --- | --- |
| [OMPAL](https://github.com/phantomhsieh/OMPAL-corpus) learners (CC BY 4.0) | 1,687 of 1,768 sentences, in halves of 23 learners | 78 with one of 叮, 睁, 刮, 椅, which the baseline lacks; one longer than 30 s; one whose marks belong to another text; one with a missing mark |
| OMPAL natives | 80 of 82 | Marks that do not fit |
| [AISHELL-3](https://www.openslr.org/93) (Apache 2.0) | 500 sentences of 6 men and 19 women who are only in its *test* part, listed in [`reserved.json`](reserved.json) | **Never train on them** |
| CSMSC | 348 of the 500 [reporting sentences](../alignment/README.md) | Characters that the baseline lacks |
| YouTube | 233 phrases of 10 channels, passages that `spoken-usage-retrieval` already had | 58 with digits or Latin letters, 19 too short, 16 with a loud background, and a channel that speaks slowly on purpose. The 18 videos are in [`reserved.json`](reserved.json) |
| [MagicData-RAMC](https://openslr.org/123) (CC BY-NC-ND 4.0) | 200 phrases from 58 random conversations | Where somebody else speaks, noise or laughter is marked |

- **The halves share their sentences.** There are only 84, so a system could learn them. The learners are apart. Clear wrong tones: 385 and 411.
- **The teachers' numbers came back** as in [models and data](../../docs/models-and-data.md#what-ompal-contains): 2,567, 370 and 347 wrong, kappa 0.44, 0.42, 0.45.
- **LATIC is not used.** Its listeners noted another tone for 115 of 27,889 syllables (0.4%), so wrong tones are not marked ([`latic.py`](latic.py)).

## Does the measuring work?

- With shuffled marks the area is 0.497, and 4.8% are found at 5% false alarms.
- One syllable of the text replaced by another, in 100 sentences of AISHELL-3: `goodness` rises there for the consonant and the vowel in all, and for the tone in 99. Syllables further away do not change.
- 20 errors of `goodness` were read. Most false alarms are in recordings where nearly the whole sentence was heard as something else. Nobody listened.

## About `snu-nia-12`

[The model](https://huggingface.co/snu-nia-12/wav2vec2-large-xlsr-53_nia12_phone-pinyin_chinese) has no licence and no description. The published file is a raw checkpoint of fairseq that Transformers cannot load; `sets_snu.py` renames its 420 or so weights. Its settings name the training data, a folder `commonvoice`, on top of XLSR-53. It lacks a neutral tone for most finals and cannot judge 3% of the tones. On read native speech it writes 92% of the labelled tones 1 to 4; the present model, whose characters we read as pinyin, 95% in AISHELL-3 and 91% in CSMSC.

## Limitations

- **French learners only,** and only 84 sentences.
- The thresholds come from learners' recordings, and all of them were made for the same corpus.
- `goodness` had no settings to choose, but `goodness` and `goodness-character` were two attempts at the same idea.
- YouTube passages may have several speakers and faint music. The voice range is measured per passage there.
- The baselines expect the tones of our rules. Before the measuring, three wrong rules were corrected that OMPAL's texts had shown: 大夫, 地 in 亲亲热热地, and 初一 before another word. On CSMSC the rules are as good as before (98.65%).
- Whisper or Qwen3 may have been trained on some of these recordings.

## Reproduce

Needs the data of the [alignment experiment](../alignment/README.md) and, for YouTube, `spoken-usage-retrieval` beside this repository. OMPAL at the revision in [`config.json`](config.json) goes unpacked to `data/experiments/test-sets/ompal/x`, the snu model with its two JSON files to `data/experiments/test-sets/snu`.

```bash
R="nice -n 15 uv run --group experiments python experiments/test-sets/sets_run.py"   # in bash
$R split && $R items
uv run python experiments/test-sets/ramc_stream.py            # 15 GB pass by, 40 minutes
$R speech
for one in youtube ramc; do for model in whisper qwen; do
  uv run experiments/test-sets/recognize.py $model data/experiments/test-sets/cut/$one-jobs.json
done; done
$R captions && $R hear && $R pitch && $R baselines && $R snu
$R score goodness shapes-both snu-nia-12 difference           # the development half
$R native goodness shapes-both snu-nia-12 difference && $R curves
```

**A new system** writes `data/experiments/test-sets/scores/<name>.jsonl` (the format is at the top of [`sets_run.py`](sets_run.py)) and then runs `score` and `native`. `--half test` is for a finished system, once: every look stays in [`results.json`](results.json). Our scores for OMPAL and AISHELL-3 are in [`scores/`](scores).

Apple M1, 16 GB. torch, transformers and swift-f0 as in `uv.lock`; mlx-whisper 0.4.3, mlx-audio 0.6.13.
