# Similar projects

Who else helps with Mandarin pronunciation, how well it works as far as anyone can tell, and what is worth taking over. Read from public pages, store reviews, source code and
forum threads on 28 December 2026. **No app was tried**: "says" means the maker's own claim.

## In short

- **The features are taken.** A verdict per syllable, a pitch curve over a native one, tone changes, your own sentences, advice on tongue and lips: several apps offer each of these.
- **Accuracy is the open question.** Of everything found, only Mira publishes results on *learners'* speech judged by teachers. Some others publish results on native speech, most publish nothing.
- **Where they fail**, by users' reports: correct speech called wrong at normal speed, tone changes ignored, a perfect score for a wrong sound, and recording that hangs.
- **What stays ours** is the combination: open code and models, error rates on learners' speech that anyone can repeat, and recordings that stay at home. No single part of it is new.

## Closest to our goal

### Mira, by DAHUA (October 2026, closed, for schools)

[Its page](https://dahua.ai/resources/introducing-mira) describes nearly the policy of our [Plan 10](../plans/10-verdict-and-guidance.md): red only when sure, yellow when not, at most a few things at once, a mistake missed rather than a
correct sound blamed. It publishes figures against teachers, on learners it was not trained on:

| | Correct ones marked wrong | Mistakes found | When it says wrong, a teacher agrees | Two teachers agree |
| --- | ---: | ---: | ---: | ---: |
| Tone 1 | under 1% | 16% | 63% | 63% |
| Tone 2 | 3% | 30% | 62% | 61% |
| Tone 3 | 1% | 17% | 70% | 70% |
| Tone 4 | 2% | 27% | 69% | 69% |
| Neutral tone (yellow only) | 3% | 13% | 13% | 23% |
| Initials (yellow only) | 2% | 15% | 18% | 34% |
| Finals (yellow only) | 1% | 17% | 24% | 40% |

**This is the most useful number in this document.** With few false alarms, a finished product finds between a sixth and a third of the wrong tones. Its data are not public, so the figures cannot be checked, nor compared directly with
[ours for OMPAL](models-and-data.md#how-well-experts-agree). It is built on [ZIPA](https://github.com/lingjzhu/zipa) for sounds and SwiftF0 for pitch. Recordings are processed on its servers.

### Ear, by Simon Edwardsson (January 2026, runs in the browser)

[The article](https://simedw.com/2026/01/31/ear-pronunication-via-ctc/) and [demo](https://simedw.com/projects/ear). A Conformer with CTC and one token per syllable with tone (1,254), trained on about 300 hours of AISHELL-1 and Primewords. Going from 75 to 9 million
parameters cost little: 98.5% to 98.3% of tones right **on native speech**; 11 MB after quantization. We found no published code or weights.

[The discussion](https://news.ycombinator.com/item?id=46832074) is the best user test we found:

- **Native speakers are marked wrong** at normal speed, among them one with a high-grade certificate in Mandarin. The author says the same: they had to over-enunciate. The training data is read speech.
- Short phrases of 2 to 4 characters worked, longer ones did not.
- One user's *wén* in 我想学中文 was heard as *guó*. The user suspects that the model learned words (中国), not only sounds. CTC without a language model does not fully prevent this.
- Tone changes were missing at first and were the first complaint.
- Silence before the first syllable pushed its score to 0. Leaving out frames where blank is likely fixed it.

### ChineseTutor (December 2026, MIT)

[ainyan03/ChineseTutor](https://github.com/ainyan03/ChineseTutor), in Japanese. **Nearly our architecture**: a Mac as server, an iPhone PWA, FastAPI, Tailscale, wav2vec2 with pinyin CTC, forced alignment, Praat pitch over a reference voice, at most two pieces of advice per attempt.
A local LLM writes the advice. Its limits, as stated: never calibrated on learners, some false alarms even on the synthesizer's own voice, a tone on a single syllable is unstable. In its code, a low third tone inside a phrase is
accepted as second, because the model hears it so with probability 0.97 even from the synthesizer.

### SpeakGoodChinese (since 2007, GPL 3)

[Website](https://www.fon.hum.uva.nl/sgc/), [web version](https://robvanson.github.io/sgc3/), [code](https://github.com/robvanson/sgc3). From the phonetics group of the University of Amsterdam, with [a paper](https://www.fon.hum.uva.nl/sgc/articles/p950I07_WeeninkEtAl2007.pdf) of 2007.

- **Good:** it draws your pitch over a template, names the tone, takes your own word lists, was used in classes, and is still repaired: recording works again since February 2026.
- **Missing:** tones only, no verdict on consonants and vowels. It does not work in Safari, by its own notice, so not on an iPhone.
- Because of its licence we learn from it, but copy no code.

## Other apps

| App | Says it does | Weak points, as far as known |
| --- | --- | --- |
| [TonePerfect](https://apps.apple.com/us/app/id6757938528) | Scores tone, initial and final of each syllable; placement test; drills by tone pair. 4.6 from 86 ratings, the most of the special apps | A review: 100% "no matter how wrong" the sound, if the tone was right. Another: it often fails to hear |
| [MandaTone](https://apps.apple.com/us/app/id6758836299) | Pitch on a five-level scale beside a native voice; map of 20 tone pairs; animated tongue and lips; first and latest recording side by side | 1 rating. Recordings are sent away |
| [ToneYin](https://apps.apple.com/us/app/id6779055529) | Names the tone you said instead and how to fix it; your own sentences; how each sound is made | No ratings yet |
| [MandarinTone](https://apps.apple.com/gb/app/id6812950756) | All of it on the phone: tone, initial, final, tone changes, pitch curve, tap a character to hear yours and the model | No ratings yet |
| [CPAIT](https://apps.apple.com/us/app/id1673600157) | Offline; syllables, tones, sounds; pitch beside native audio; 5,000 phrases | A review: the analysis hangs, speech is not picked up |
| [Atone](https://www.atone.fun/) | Which tone came out instead, and in which neighbourhood; decks from Pleco and Anki | States that neutral tones are skipped and tone changes not graded |
| [Laoshi](https://laoshi.io/apps-to-practice-chinese-tones-2026/) | Separate sound and tone scores on textbook word lists; names the slip in words | – |
| [SayMei Tone Checker](https://www.saymei.app/best-ai-apps-to-learn-chinese) | Free, in the browser: your pitch beside a target | Names the right tone in 80% of 984 *reference* recordings. One word at a time |
| [Mandarin Tone Trainer](https://mandarintonetrainer.com/) (2019) | Pitch and the tone it sounded like | [Users](https://news.ycombinator.com/item?id=21851495): the teacher's own recording was judged wrong; trouble with deep voices |

Also seen: [Red Bamboo](https://apps.apple.com/us/app/id6784808654) and [ToneDetector](https://apps.apple.com/us/app/id495002820) (single syllables), [ToneDeck](https://apps.apple.com/us/app/id6781681922).

**Courses.** HelloChinese, SuperChinese and Duolingo have speaking exercises inside a wider course. Comparisons on the web call Duolingo lenient on tones and disagree about HelloChinese, but most are written by competitors and none measured it.

**Services for developers.** [Azure](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-pronunciation-assessment), SpeechSuper, [iFLYTEK](https://global.xfyun.cn/products/ise) and Alibaba score pronunciation for a fee and need the recording. According to Mira's comparison none publishes its accuracy against teachers, and Azure gives no separate tone result.

## Other open projects

All small, most from 2026 and with no users yet. "No licence" means: read, do not copy.

| Project | Worth a look | Licence |
| --- | --- | --- |
| [tonelab](https://github.com/yuyuu-8/tonelab) | Measures itself: 4% of correct syllables called wrong, 94% of swapped tones noticed, 7.5% of syllables in two-syllable words not judged. **Native recordings with another tone asked for, not learners.** Finds syllable borders by loudness only, because aligning by melody hides tone mistakes | none |
| [hanyuyin](https://github.com/Kratso/hanyuyin) | All in the browser: a 40 MB Charsiu model aligns and scores sounds. Accepts more than one reading of third tones; creaky voice counts *for* a third tone | none |
| [tonemi](https://github.com/ajaranbior/tonemi) | Plays the learner's mistake: the same voice with its pitch moved to the wrong tone. Ear training that goes to the weakest pairs. Native words from Audio-CMN and Lingua Libre | none |
| [mandarin-tone-classifier-v2](https://github.com/alibizho/mandarin-tone-classifier-v2) | A small head on a frozen Qwen3-ASR: 95.9% on AISHELL-3, unseen speakers, native. A baseline for Plan 08 | none |
| [tone-me](https://github.com/tone-me/tone-me) | wav2vec2 on single syllables of AISHELL-3, from MIT students (2023). No longer hosted | MIT |
| [ja-mandarin-pronunciation-errors](https://github.com/subarasi520/ja-mandarin-pronunciation-errors) | 31 typical mistakes of Japanese speakers, each with sources and a grade of evidence | non-commercial |

### Ready models

| Model | Writes | Verdict |
| --- | --- | --- |
| [snu-nia-12 phone-pinyin](https://huggingface.co/snu-nia-12/wav2vec2-large-xlsr-53_nia12_phone-pinyin_chinese) | Initials and finals **with tones**, the units of our Plan 09 | No licence and no model card. [Compared](../experiments/test-sets/README.md) on OMPAL: it finds 45% of the wrong tones where one teacher finds 57% and our baseline 42%. Not for the app |
| [ZIPA](https://github.com/lingjzhu/zipa) | IPA, many languages; 64 M or 300 M | Weights CC BY 4.0 (the `ns` ones non-commercial). Not checked for Mandarin tones. A second opinion on sounds |
| [PinyinASR](https://huggingface.co/NewComer00/PinyinASR-quant) | Pinyin without tones, 98 MB | Apache 2.0. A baseline for syllables |
| [see-my-voice](https://huggingface.co/sturka/see-my-voice-mandarin-phone-ctc) | Initials, finals and tones apart | Trained on 300 examples, 70% errors in its own test of two recordings. Not usable |

## What to take over

Numbers 1, 2, 4 and 9 are steps in the plans named. The rest are proposals.

1. **Test on native speakers at normal speed** ([done](../experiments/test-sets/README.md) for the baselines; Plans 09, 10). The commonest complaint about others. Publish false alarms on fluent speech beside those on learners.
2. **Compare with ready models before training** ([done](../experiments/test-sets/README.md) for the snu model on OMPAL; Plan 09). If ours does not beat it, that is worth knowing early.
3. **Expect to find few mistakes** (Plan 10). At 2% false alarms, Mira finds 16 to 30% of wrong tones. Our baseline finds 25% of the clear ones on OMPAL. A similar result is a success, not a failure.
4. **Several accepted readings, and a low third tone** (Plans 08, 09). Make sure that a half third is not heard as a second tone; ChineseTutor had to work around it.
5. **Ignore blank frames when scoring a sound** (Plans 01, 09), with a test that puts a second of silence first.
6. **Check for learned words** (Plan 09): replace one syllable in a common word (中国 with another second syllable) and see whether the model still writes the word.
7. **Creaky voice is evidence for a third tone** (Plan 08), not only a gap in the pitch.
8. **Which tone, after which tone** (Plans 11, 16): a map of the 20 pairs, as MandaTone and Atone have it.
9. **Hear your mistake** (Plan 10): the reference voice with the tone you said, then with the right one. Only tonemi does something like it, for listening.
10. **Never let recording fail silently** (done on the practice page). Hanging and missed speech are what reviews of paid apps complain about.

**Not to take over:** role-play with an AI, streaks, courses, and one overall score out of 100.

## Still open

- **Nobody has compared these apps on the same recordings.** Ten recordings with known mistakes, played to Mira's trial, TonePerfect, MandarinTone and Ear, would tell more than this page ([Plan 17](../plans/17-the-owners-voice.md)).
- We found no discussion on Reddit through search, so users' views come from two Hacker News threads and a few store reviews.
