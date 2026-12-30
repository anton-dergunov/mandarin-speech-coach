# Models and data

What can be used, under which licence, and what is known about it. Checked on 28 December 2026 unless noted. "Preliminary" marks a quick check that an experiment has to repeat.

## Speech of learners

The most valuable data here: real mistakes, judged by people who teach Chinese.

| Corpus | Content | Judged | Licence, access |
| --- | --- | --- | --- |
| **[OMPAL](https://github.com/phantomhsieh/OMPAL-corpus)** ([paper](https://www.isca-archive.org/interspeech_2025/hsieh25b_interspeech.html), 2025) | 46 French learners, 1,768 sentences, 19,775 characters; 3 native speakers with 82 sentences. Only 84 different sentences, in traditional characters | Consonant, vowel and tone of every character, right or wrong, by 3 of 4 teachers; accuracy, fluency and prosody per sentence | CC BY 4.0, 250 MB on GitHub |
| [LATIC](https://dx.doi.org/10.21227/mqtj-qh10) (2021) | 4 learners (two Russians, a Korean, a Chadian), 2,579 utterances, 4 h | **Only which words were said.** Its pinyin has another tone than the text for 0.4% of the syllables, so wrong tones are not marked: not usable for judging verdicts ([checked](../experiments/test-sets/latic.py) on 29 December 2026) | CC BY; 390 MB on IEEE DataPort, with a free account |
| [Griffith](https://doi.org/10.4225/01/549223A3704CF) (2014) | Australian beginners, 22 sentences | Annotated; kind not checked | CC BY-ND 4.0 |
| iCALL (2015) | 305 learners, 142 h | Yes | Not public |

### What OMPAL contains

Counted from its score files, by [`sets_run.py split`](../experiments/test-sets/sets_run.py). Each score is the majority of three teachers.

| | Wrong | Of 19,775 characters |
| --- | ---: | ---: |
| Tone | 2,567 | 13.0% |
| Consonant | 370 | 1.9% |
| Vowel | 347 | 1.8% |

### How well experts agree

| | Kappa of two teachers | If one says wrong, a second agrees | One teacher against the two others: false alarms | mistakes found |
| --- | ---: | ---: | ---: | ---: |
| Tone | 0.44 | 52% | 4.5% | 57% |
| Consonant | 0.42 | 44% | 1.0% | 60% |
| Vowel | 0.45 | 46% | 0.8% | 61% |

The last two columns take the cases in which the two others agree. *False alarms* are correct sounds that the one teacher called wrong.

- **This is the level to aim at:** for tones, half of the mistakes found with 4 to 5 false alarms per 100 correct syllables is as good as one teacher.
- 796 tones were marked wrong by all three teachers, 2,114 by only one. The first kind is what an app must not miss, the second is what "unsure" is for.
- With 370 and 347 cases, consonants and vowels can be tested roughly, but not each sound on its own.
- Learners differ a lot: from 0 to 68 tones per learner were marked wrong by all three. So the learners are [split](../experiments/test-sets/split.json) into 23 for development and 23 for the test. The 84 sentences are the same in both.

### How well the baselines judge

[Measured](../experiments/test-sets/README.md) on 29 December 2026: wrong tones of the 23 test learners, on the cases in which two teachers agree, at the false alarms of the third (4.9%). [In simple terms](judging.md).

| | Wrong tones found |
| --- | ---: |
| One teacher | 57% |
| `snu-nia-12`, a ready model that writes pinyin | 45% (39 to 51) |
| **Belief of the baseline model in the tone** ("goodness") | **42%** (33 to 50) |
| Distance to the expected pitch curves | 30% (26 to 36) |

- **"Heard differently" is not a verdict.** That is what the practice page shows. It notices 79% of the clear wrong tones, but marks 15% of learners' correct ones, and over 20% of native speakers' at normal speed.
- **Read speech flatters.** At one threshold, "goodness" blames 5% of learners' correct tones, 0.6% of native tones in AISHELL-3, and 5% in YouTube videos and conversations.
- **At normal speed a quarter of the syllables have no pitch curve,** so pitch alone cannot carry a verdict.

## Speech of native speakers

| Corpus | Content | Use | Licence |
| --- | --- | --- | --- |
| **[AISHELL-3](https://www.openslr.org/93)** | 218 speakers, 85 h, 88,035 utterances, 19 GB; characters and pinyin with tones (over 98% right, says the publisher), as spoken. Single files are at `shenyunhang/AISHELL-3` on Hugging Face; the copy at `AISHELL/AISHELL-3` is incomplete | The [expected pitch shapes](tones-and-pitch.md#the-shape-to-expect), from 40 speakers; training both models. **25 speakers are [reserved](../experiments/test-sets/reserved.json) for tests** | Apache 2.0 |
| [MagicData-RAMC](https://openslr.org/123) | 180 h of conversation on phones, 663 speakers, many with a regional accent; transcribed by hand | Testing at normal speed only: 200 phrases | CC BY-NC-ND 4.0: only numbers are published |
| YouTube | 233 phrases of 18 videos that `spoken-usage-retrieval` already had, with creators' captions, which are not always what was said | Testing at normal speed only | Not free: stays local, only numbers and video ids are published |
| [AISHELL-1](https://www.openslr.org/33/) | about 178 h, characters only | More training data if needed | Apache 2.0 according to its page; check before use |
| CSMSC (Biaobei) | One speaker, 10,000 sentences; hand-checked times of initials and finals; tones as spoken | Testing alignment and tone rules | Not found in writing: stays local, only numbers are published |
| [Tone Perfect](https://tone.lib.msu.edu/) | Every syllable in four tones, 6 speakers | Not planned: single syllables, and now given on request only | Not found |

## Models

| Model | Size | Licence | Role |
| --- | --- | --- | --- |
| [wav2vec2-large-xlsr-53-chinese-zh-cn](https://huggingface.co/jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn) | about 315 M parameters | Apache 2.0 | Writes characters. **The baseline**, used by the library |
| [snu-nia-12](https://huggingface.co/snu-nia-12/wav2vec2-large-xlsr-53_nia12_phone-pinyin_chinese) | about 315 M | **None**, and no model card | Writes initials and finals with tones. Only to compare with. Its file is a raw fairseq checkpoint; [our script](../experiments/test-sets/sets_snu.py) converts it |
| [chinese-wav2vec2-base](https://huggingface.co/TencentGameMate/chinese-wav2vec2-base), [chinese-hubert-base](https://huggingface.co/TencentGameMate/chinese-hubert-base) | base, about 95 M | MIT | Not trained to write anything yet: the start for our pinyin model |
| [Qwen3-ForcedAligner-0.6B](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B-hf) | 918 M | Apache 2.0 | Aligner to compare with |
| [mms-300m-1130-forced-aligner](https://huggingface.co/MahmoudAshraf/mms-300m-1130-forced-aligner) | 315 M | CC BY-NC 4.0 | Aligner to compare with; not for the app |
| [Montreal Forced Aligner](https://montreal-forced-aligner.readthedocs.io/) with `mandarin_mfa` 3.0.0 | – | MIT; model and dictionary CC BY 4.0 | [Our tool](../tools/mfa/README.md) for checking alignment where nobody labelled it. Its Docker image is for Intel processors only and runs emulated on Apple silicon |
| [Charsiu](https://github.com/lingjzhu/charsiu) | – | MIT (code) | Older neural aligner with Mandarin models, last news in 2022. A fallback |
| [SwiftF0](https://github.com/lars76/swift-f0) 0.3.0 | 14,386 parameters | MIT | **Extracts the pitch**, used by the library |
| [Praat](https://www.fon.hum.uva.nl/praat/) through [Parselmouth](https://github.com/YannickJadoul/Parselmouth) | – | GPL 3 | Extractor to compare with, in experiments only |
| [Kokoro 1.1-zh](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) | 82 M | Apache 2.0; its Python package installs `phonemizer`, GPL 3 | **The reference voices on this computer**, `zm_029` and `zf_078`. Version 1.0 made the test recordings |

### Google's voices

[Chosen by ear](../experiments/reference-voice/README.md) on 29 December 2026. [Prices](https://cloud.google.com/text-to-speech/pricing) and [retirement dates](https://docs.cloud.google.com/text-to-speech/docs/gemini-tts) of 30 December 2026:

| Voices | Told our pinyin | Price |
| --- | --- | --- |
| **Gemini 3.8 Flash,** "Vindemiatrix" and "Charon" | no | no free use; $9 for a million tokens of sound until the end of 2026, then $18 |
| **Gemini 3.1 Flash (preview), "Charon", the default** | no | no free use; $20 for a million tokens of sound, which is about $0.03 a minute. **Retired on 28 February 2027** |
| Gemini 2.5 Flash, "Kore" | no | no free use; half of that. Retired on 15 June 2027 |
| WaveNet A and C | yes | 4 million characters a month free, then $4 for a million |
| Chirp 3 HD, "Kore" and "Charon" | no: told, it [adds syllables](../experiments/reference-voice/README.md#chirp-3-must-not-be-told-the-pinyin) | 1 million characters a month free, then $30 for a million |

- **What is recorded keeps playing** when Google retires a model. Only new phrases need another voice.
- **Gemini 3.8 is not in the Text-to-Speech API** but in the [Agent Platform API](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/overview), with the same login. The direction has a field of its own there. About 12 requests a minute pass.
- **Its library of 2,150 voices has one woman and one man from China;** all others are general or for other languages. [Compared](../experiments/slow-speech/README.md#a-newer-model) with the general ones, she was not the best.

We found no ready model that writes pinyin with tones and may be used in an app; `snu-nia-12` has no licence. The nearest research: [phonological features with wav2vec2](https://arxiv.org/abs/2606.22022) (2026, [code](https://github.com/Evanchan1923/MDD_SpeechAttribute)) and
[HuBERT with pitch](https://arxiv.org/abs/2406.04595) (2024). Both train on native speech only and test on LATIC, where [wrong tones are not marked](#speech-of-learners). Both reject about a quarter of the sounds that were right, far too many for a learner.

## Alignment: what is known

[Measured](../experiments/alignment/README.md) on 28 December 2026 against the hand-checked times of CSMSC: 348 sentences, 9,692 starts and ends of syllables, one studio speaker, after removing the constant offset of each system.

| Aligner | Within 50 ms | Median error | At a pause, within 50 ms |
| --- | ---: | ---: | ---: |
| **Ours**, with the baseline model | **97.2%** | 12 ms | 81% |
| MMS | 98.7% | 10 ms | 98% |
| Montreal aligner | 98.1% | 8 ms | 97% |
| Qwen3 | 87.9% | 23 ms | 76% |

- **Ours stays.** It needs no offset, and 0.12 s per sentence.
- **After a silence, a hissing initial (`j q x z c s zh ch sh f`) starts about 50 ms late:** the hiss is quieter than the limit for silence. The final, which carries the tone, is hardly touched.
- **The final** begins at our start plus the usual length of its initial, from 36 ms for `d` to 108 ms for `q`: 97.9% within 50 ms. A fixed 30 ms gives 70.9%.
- **On learners it is less sure.** There, ours and the Montreal aligner agree within 50 ms on only 67% of the borders. Learners repeat words, so there is more speech than text, and their rooms are noisier. A syllable shorter than 60 ms means that it, or its neighbour, was not found.

The [Montreal aligner](../tools/mfa/README.md) runs in Docker with one command. It is exact but not a truth: in 3 of the 20 learners' sentences with the largest differences, it was the one that was wrong.

For English, [a survey of 2026](https://arxiv.org/abs/2606.18466) puts phone borders of the Montreal aligner at 12 to 14 ms mean error, and neural aligners at 11 to 47 ms. It has no Mandarin results.

### How ours works

The baseline model marks each character with a short spike of one or two frames of 20 ms. `forced_align` finds the spikes, and then the characters fill the gaps between them, except where the recording is
silent for 0.15 s or longer.

**Where in the gap does the next syllable begin?** Not in the middle: the spike comes about 0.03 s after its syllable has begun, so most of the gap belongs to the syllable before. The border at 0.8 of the gap was within 1 point of the best of 198 combinations of settings.

### Characters that the baseline does not know

Its vocabulary has 3,441 common Chinese characters, with odd gaps: 啤, 饺, 碗, 筷, 椅, 帽, 喂, 咳 and 嗽 are missing, and so are nearly all traditional ones. 27% of the 10,000 CSMSC sentences have at least one unknown character, and 4% of the sentences of OMPAL, once they are in simplified characters. The library refuses such a phrase and
names the character. The [pinyin model](../plans/09-pinyin-model.md) ends this problem; [Plan 12](../plans/12-unknown-characters.md) has the likely cause and two stopgaps.

**Why this model, then?** The prototype used it from July 2025, only to time syllables, while Whisper wrote the text. No comparison from that time is recorded. The rebuild kept it as the starting point: it is ready to use, openly licensed, and writes what it hears without a language model. It times syllables well. The characters that it writes blame too much, but its probabilities are [our best verdict so far](#how-well-the-baselines-judge).

## Training

- **Kaggle** first: two T4 GPUs, sessions of up to 12 hours, 40 GPU hours a week on the owner's account (its settings page shows the current figure).
- The way of working comes from [`task-concept-retrieval`](https://github.com/anton-dergunov/task-concept-retrieval/blob/main/docs/f1-kaggle-run.md): interactive sessions, one queue per GPU, runs that pause and resume, and a session that saves its results and ends by itself.
- Learners' speech is for testing. If OMPAL is ever used for training, then split by speaker, and said so in the report.
