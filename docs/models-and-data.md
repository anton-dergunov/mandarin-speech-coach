# Models and data

What can be used, under which licence, and what is known about it. Checked on 28 December 2026 unless noted. "Preliminary" marks a quick check that an experiment has to repeat.

## Speech of learners

The most valuable data here: real mistakes, judged by people who teach Chinese.

| Corpus | Content | Judged | Licence, access |
| --- | --- | --- | --- |
| **[OMPAL](https://github.com/phantomhsieh/OMPAL-corpus)** ([paper](https://www.isca-archive.org/interspeech_2025/hsieh25b_interspeech.html), 2025) | 46 French learners, 1,768 sentences, 19,775 characters; 3 native speakers with 82 sentences. Only 84 different sentences | Consonant, vowel and tone of every character, right or wrong, by 3 of 4 teachers; accuracy, fluency and prosody per sentence | CC BY 4.0, 250 MB on GitHub |
| [LATIC](https://dx.doi.org/10.21227/mqtj-qh10) (2021) | 4 learners (Russian, Korean, French, Arabic), 2,579 utterances, 4 h | What was actually said | On IEEE DataPort; terms not checked |
| [Griffith](https://doi.org/10.4225/01/549223A3704CF) (2014) | Australian beginners, 22 sentences | Annotated; kind not checked | CC BY-ND 4.0 |
| iCALL (2015) | 305 learners, 142 h | Yes | Not public |

### What OMPAL contains

Counted from its score files. Each score is the majority of three teachers.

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

## Speech of native speakers

| Corpus | Content | Use | Licence |
| --- | --- | --- | --- |
| **[AISHELL-3](https://www.openslr.org/93)** | 218 speakers, 85 h, 88,035 utterances, 19 GB; characters and pinyin with tones (over 98% right, says the publisher) | Training both models | Apache 2.0 |
| [AISHELL-1](https://www.openslr.org/33/) | about 178 h, characters only | More training data if needed | Apache 2.0 according to its page; check before use |
| CSMSC (Biaobei) | One speaker, 10,000 sentences; hand-checked times of initials and finals; tones as spoken | Testing alignment and tone rules | Not found in writing: stays local, only numbers are published |
| [Tone Perfect](https://tone.lib.msu.edu/) | Every syllable in four tones, 6 speakers | Not planned: single syllables, and now given on request only | Not found |

## Models

| Model | Size | Licence | Role |
| --- | --- | --- | --- |
| [wav2vec2-large-xlsr-53-chinese-zh-cn](https://huggingface.co/jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn) | about 315 M parameters | Apache 2.0 | Writes characters. **The baseline**, used by the library |
| [chinese-wav2vec2-base](https://huggingface.co/TencentGameMate/chinese-wav2vec2-base), [chinese-hubert-base](https://huggingface.co/TencentGameMate/chinese-hubert-base) | base, about 95 M | MIT | Not trained to write anything yet: the start for our pinyin model |
| [Qwen3-ForcedAligner-0.6B](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B-hf) | 918 M | Apache 2.0 | Aligner to compare with |
| [mms-300m-1130-forced-aligner](https://huggingface.co/MahmoudAshraf/mms-300m-1130-forced-aligner) | 315 M | CC BY-NC 4.0 | Aligner to compare with; not for the app |
| [Montreal Forced Aligner](https://montreal-forced-aligner.readthedocs.io/) with `mandarin_mfa` 3.0 | – | model CC BY 4.0 | Checks alignment where nobody labelled it. Its Docker image is for Intel processors only |
| [Charsiu](https://github.com/lingjzhu/charsiu) | – | MIT (code) | Older neural aligner with Mandarin models, last news in 2022. A fallback |
| [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) | 82 M | Apache 2.0 | Speech for test recordings; one candidate for the reference voice |

We found no ready model that writes pinyin with tones and can be used as it is. The nearest research: [phonological features with wav2vec2](https://arxiv.org/abs/2606.22022) (2026, [code](https://github.com/Evanchan1923/MDD_SpeechAttribute)) and
[HuBERT with pitch](https://arxiv.org/abs/2406.04595) (2024). Both train on native speech only and test on LATIC. Both reject about a quarter of the sounds that were right, far too many for a learner.

## Alignment: what is known

[An experiment in `spoken-usage-retrieval`](https://github.com/anton-dergunov/spoken-usage-retrieval/blob/main/experiments/chinese-word-timing/README.md) compared aligners with the hand-checked times of CSMSC, on 200 sentences:

| Aligner | Median error of a word's start | Within 0.2 s |
| --- | ---: | ---: |
| MMS | 0.03 s | 100% |
| Qwen3 | 0.03 s | 100% |
| The baseline, `wav2vec2-large-xlsr-53-chinese-zh-cn` | 0.04 s | 96% |

It measured whole words, on one studio speaker. For tones we need the borders of syllables and finals, and learners' speech.

For English, [a survey of 2026](https://arxiv.org/abs/2606.18466) puts phone borders of the Montreal aligner at 12 to 14 ms mean error, and neural aligners at 11 to 47 ms. It has no Mandarin results.

### How ours works

The baseline model marks each character with a short spike of one or two frames of 20 ms. `forced_align` finds the spikes, and then the characters fill the gaps between them, except where the recording is
silent for 0.15 s or longer.

**Where in the gap does the next syllable begin?** Not in the middle: the spike comes about 0.03 s after its syllable has begun, so most of the gap belongs to the syllable before. On hand-checked times of CSMSC
(150 sentences, 1,650 borders without a pause; one speaker):

| Border, as a share of the gap | Median error | More than 50 ms off |
| --- | ---: | ---: |
| 0.5, the middle | −63 ms | 71.5% |
| 0.7 | −26 ms | 11.5% |
| **0.8, chosen** | −8 ms | **1.9%** |
| 0.9 | +10 ms | 4.2% |
| 1, at the spike | +28 ms | 17.2% |

The [sample recordings](../samples/README.md), whose times are known from the synthesizer, agree: median error −10 ms, 94% of 50 starts and ends within 50 ms. **Preliminary,** 28 December 2026: the script was not kept, and the
share was chosen on the same sentences that the table shows. [Plan 02](../plans/02-mfa-and-alignment.md) measures it properly, on others.

### Characters that the baseline does not know

Its vocabulary has 3,439 common Chinese characters, with odd gaps: 啤, 饺, 碗, 筷, 椅, 帽, 喂, 咳 and 嗽 are missing, and so are nearly all traditional ones. 27% of the 10,000 CSMSC sentences have at least one unknown character. The library refuses such a phrase and
names the character. The [pinyin model](../plans/09-pinyin-model.md) ends this problem.

## Training

- **Kaggle** first: two T4 GPUs, sessions of up to 12 hours, 40 GPU hours a week on the owner's account (its settings page shows the current figure).
- The way of working comes from [`task-concept-retrieval`](https://github.com/anton-dergunov/task-concept-retrieval/blob/main/docs/f1-kaggle-run.md): interactive sessions, one queue per GPU, runs that pause and resume, and a session that saves its results and ends by itself.
- Learners' speech is for testing. If OMPAL is ever used for training, then split by speaker, and said so in the report.
