# How exact is our alignment?

**Status:** complete, 28 December 2026.

**Decision: our alignment stays.** On 348 new sentences of one studio speaker, 97.2% of all syllable borders are within 50 ms of the hand-checked times (95% interval 96.9 to 97.6). The rule asked for 90%. No setting changed and no offset is needed.

**That holds for clean, fluent speech.** On learners, nobody marked the times, and ours and the Montreal aligner (MFA) agree within 50 ms on only 67% of the borders. The largest differences come from learners who say a part of the phrase twice.

## The rule, written before the results

It is in [`config.json`](config.json). In short: all starts and ends count, pauses included; the constant offset of each system is measured on other sentences and removed; ours stays if at least 90% of its borders are within 50 ms. Otherwise the best system takes over that passes, may be used in an open app, and
needs less than a second per sentence. MMS (licence) and MFA (a new process for every phrase) were only compared.

## Results on hand-checked times

CSMSC, 500 sentences that no earlier look had used. Our baseline model does not know a character in 152 of them (30%), so the table shows the 348 sentences (9,692 borders) that all four could do.

| System | Within 50 ms | Median error | 95% are within | Offset removed | Time per sentence | Memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Ours** | **97.2%** | 12 ms | 41 ms | −8 ms | 0.12 s | 2.6 GB |
| MMS | 98.7% | 10 ms | 32 ms | +2 ms | 0.12 s | 2.5 GB |
| MFA | 98.1% | 8 ms | 36 ms | −12 ms | 0.08 s, plus 20 s to start | not measured |
| Qwen3 | 87.9% | 23 ms | 67 ms | −24 ms | 0.22 s | 3.4 GB |

- On all 500 sentences the others reach the same: MMS 98.7%, MFA 98.2%, Qwen3 87.7%. They had no failures.
- **Without removing the offset** ours has 97.5%, so the library needs no correction. Qwen3 falls to 75.9%.
- MFA adapts to a speaker over all sentences of that speaker. For one phrase in an app it could not.
- **Settings.** The best of 198 combinations on the choosing sentences gained 0.8 points, less than the 1 point that the rule asks for a change. So 0.8 of the gap, 0.15 s and 0.5 s stay.

### Where ours is weak

| Borders | Ours | MMS | MFA | Qwen3 |
| --- | ---: | ---: | ---: | ---: |
| Between two syllables, no pause | 99.4% | 99.0% | 98.4% | 91.1% |
| At a pause | **81.4%** | 97.6% | 96.8% | 76.0% |
| First start and last end | **85.5%** | 96.0% | 96.9% | 57.5% |

Each system on its own sentences.

*Found afterwards; the decision does not use it.* **After a silence, syllables that begin with a hiss (`j q x z c s zh ch sh f`) start too late,** typically by 50 ms: only 47% of 210 are within 50 ms, against 83% of the 464 others. The hiss is quieter than our limit for silence, 30 dB below the loudest moment. It hardly touches the pitch, which is read in the final.

A lower limit is no simple cure. At −35 dB and with pauses from 0.1 s, the choosing sentences rise from 97.0 to 98.1%, but learners' recordings are noisier, and there the first and last borders move away from MFA (59 to 56%; at −40 dB 53%). So a limit measured from each recording's own noise was tried next.

### A limit that follows the noise: not adopted

*28 December 2026, after the results above.* The rule, in `config.json` under `silence`, was written before this part: at least 1 point more on the choosing sentences, and no loss on learners. The limit is a low percentile of the loudness plus a margin, between 45 and 30 dB below the loudest moment. 18 combinations were tried on the stored spikes.

| Borders within 50 ms | Now | Best of 18 |
| --- | ---: | ---: |
| Choosing sentences, all | 97.0% | 97.8% |
| – at a pause | 79.3% | 90.9% |
| – first start and last end | 89.9% | 93.6% |
| – starts with a hiss after silence | 57.9% | 72.9% |
| Learners, agreement with MFA | 67.5% | 70.5% |

**The gain is 0.8 points, so −30 dB and 0.15 s stay,** and the reporting sentences were not looked at. The best one takes the 20th percentile plus 10 dB, and pauses from 0.1 s. Shorter pauses alone, at the fixed −30 dB, already give 97.6%, so most of the gain is not from the noise. On learners, 17 of the 18 agree better with MFA than now, or as well, but with 50 sentences and no truth this is a hint. If late starts ever hurt a verdict, begin here. All numbers are in [`silence.json`](silence.json).

## Where the final begins

Pitch is read in the final, and the baseline model times whole characters only.

| Estimate | Syllables | Within 50 ms | Median error |
| --- | ---: | ---: | ---: |
| **Our start plus the usual length of that initial** | 3,799 | **97.9%** | 13 ms |
| Our start plus 30 ms for all | 3,799 | 70.9% | 33 ms |
| MFA, on all 500 sentences | 4,947 | 99.6% | 18 ms |
| MFA, where it counts the glide to the initial (`xʷ a n` for *huan*) | 707 | 99.9% | 24 ms |

The usual lengths are medians from the choosing sentences, from 36 ms for `d` to 108 ms for `q`; all are in [`results.json`](results.json). They come from one trained speaker. Learners speak more slowly (a syllable of ours lasts 0.29 s instead of 0.22, by the median), so expect longer ones.

## Learners

50 sentences of OMPAL, at least one of each of the 46 learners. This is a distance between two systems, not an error.

| Two systems | Borders within 50 ms of each other | Sentences far apart, of 50 |
| --- | ---: | ---: |
| Ours and MMS | 92% | 3 |
| Qwen3 and MFA | 82% | 5 |
| Ours and MFA | 67% | 11 |
| Ours and Qwen3 | 64% | 10 |

"Far apart": a tenth of the borders differ by more than 0.2 s. On CSMSC, ours and MFA are within 50 ms on 95.6%. Ours and MMS share their method and a related model, so their agreement proves little.

**The 20 sentences where ours and MFA differ most,** judged from their spectrograms. Nobody listened.

| What happened | Sentences | Example |
| --- | ---: | --- |
| The learner repeats or restarts, so there is more speech than text | 7 | `00203834`: 才半个多月 is said twice. MFA spreads the text over both, ours takes the second but leaves 才 at the first |
| Small differences, mostly how far a last syllable reaches | 5 | `00200301` |
| MFA is wrong | 3 | `00202109`: 生 and 学 share the sound of 学 |
| Ours is wrong | 3 | `00202205`: 和 begins 0.5 s early, in noise. `00201810`: 很 gets 20 ms, 高 the rest of it |
| Both are wrong, or unclear | 2 | `00201912`: 他 |

**A sliver is a warning.** Ours gave a syllable less than 60 ms in 5 of 50 learners' sentences, and in 6 of 348 on CSMSC, where almost no real syllable is that short. Such a syllable, or its neighbour, was not found, and its curve should not be judged.

## Limitations

- One studio speaker with a standard accent stands behind every number with a truth. The sentences are read, not spoken freely.
- Qwen3 and MMS may have been trained on CSMSC. MFA's training data were not checked for it.
- MMS used its own best settings of the 198, ours the present ones.
- 15 of 515 sentences were passed over because characters and labelled syllables do not pair, mostly r-coloured ones. How ours handles 儿 was not measured.
- The licence of CSMSC was not found in writing. Its texts, labels and recordings stay local; here are only errors in milliseconds.

## Method

- **Sentences.** 300 of numbers 1 to 635 for choosing, 500 of 637 to 1344 for the report, drawn at random. The first look in December had used the older ones.
- **Input.** The same 16 kHz recording and the plain text for all. Readings come from the dictionary (`pypinyin`), as in the app, not from the labels.
- **MMS** gets toneless pinyin and our own `align` and `widen`. **MFA** gets one "word" per syllable ([how](../../tools/mfa/README.md)). OMPAL's traditional characters became simplified ones; 78 of its 1,768 sentences contain a character that the baseline lacks, and were not drawn.
- **Machine.** Apple M1, 16 GB. torch 2.16.0, torchaudio 2.11.1, transformers 5.27.1, MFA 3.4.5. Model revisions are in `config.json`.

## Reproduce

Needs Docker, `curl`, `bsdtar`, and about 13 GB for the image, the models and the data.

```bash
docker build --platform linux/amd64 -t speech-coach-mfa:3.4.5 tools/mfa
R="uv run --group experiments python experiments/alignment/run.py"
$R corpus && $R sample
for system in ours mms qwen mfa; do $R align --system $system; done
$R report && $R pictures
$R silence
```
