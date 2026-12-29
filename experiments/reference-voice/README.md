# Which voice should a learner copy?

**Status:** waiting for the owner's listening. Everything before it is done, 29 December 2026.

**No voice is chosen yet.** Eight voices from four systems passed the check by program and are now compared by ear, without names. Two systems are out:

| System | Runs | Told our pinyin | Best woman | Best man | |
| --- | --- | --- | ---: | ---: | --- |
| Kokoro 1.1-zh | on the computer | yes | 1 (`zf_078`) | 1 (`zm_029`) | listened to |
| Google WaveNet | cloud | yes | 3 (A) | 0 (C) | listened to |
| Google Chirp 3 HD | cloud | yes | 2 (Kore) | 3 (Charon) | listened to |
| Google Gemini 2.5 and 3.1 | cloud | no | 0 (2.5, Kore) | 0 (3.1, Charon) | listened to |
| Kokoro 1.0 | on the computer | yes | 9 | 6 | **out** |
| Qwen3-TTS 1.7B, 8 bit | on the computer | no | 10 | 26 | **out** |

The numbers are suspicious syllables in the first recording of 20 phrases, about 107 syllables. The limit is 5.

**Two things are already settled:**

- **A voice that can be told the pinyin says what it is told,** also where a character has two readings. So 了 cannot become `liǎo` by a bad guess of the system.
- **We send the tones as spoken** (`ni2 hao3`), not those of the dictionary (`ni3 hao3`).

## The question and the rules

Every phrase of the app shall be heard, spoken well. The voice is the model for the learner's ear, so a wrong reading or tone is worse than a dull voice. The rules are in [`config.json`](config.json), written before any result:

- **Suspicious** is a syllable that our own check flags for this voice, but for fewer than half of the other voices. Our check is often wrong itself, so one flag alone says little.
- **Out** is a voice with a wrong reading or tone that stays in a second recording and that the owner also hears.
- **The default** is the voice with the highest average mark. If its lead over the best local voice is smaller than the owner's own variation between repeated screens, the local one wins.

**Changed after the program check, before any listening:** the limit of 5 suspicious syllables, which takes out Kokoro 1.0 and Qwen3-TTS; the two Gemini models count as one system; second recordings only for voices that could still win; control questions. So the limit was set with the numbers in view. It is not a close call: the systems that are left have a voice with at most 3, the others have at least 6 for one of the two voices needed.

## Told the pinyin, does a voice obey?

**Yes: 198 of 200 recordings are nearer to the reading that was asked for.** Ten voices said ten syllables with two possible readings, such as 长 as `cháng` and as `zhǎng`, once in each. The sounds were compared with those of the other nine voices, by an inner layer of the acoustic model. The layer was chosen by the same 200, but it hardly matters: every layer tried gives 194 to 198.

**Reading freely, Google's voices choose our reading every time:** 120 of 120, from 12 voices and the same ten syllables. This confirms the readings of our library as much as the voices. See [`readings.json`](readings.json).

This test was added because the ordinary check cannot see such mistakes, as the next section shows.

## What the check notices

Ten mistakes were made on purpose in one voice of each told system, 40 in all. The check noticed 23.

| Mistake | Noticed |
| --- | ---: |
| Another sound or tone that the character never has | 22 of 24 |
| Another reading of the same character (好 `hào`, 长 `cháng`, 行 `xíng`, 觉 `jué`) | 1 of 16 |

The reason is simple. Our model writes characters, not sounds. It writes 长 for both readings, and the library then reads it as we expect. **The app has the same blind spot for a learner's mistakes** until our own model hears pinyin.

## Which tones to send?

Google does not say whether it wants the dictionary's tones or the spoken ones. Five phrases with chains of third tones, 一 and 不 were said both ways. Counted is how often the nearest expected shape is an accepted tone:

| System | As spoken | As in the dictionary | Characters only |
| --- | ---: | ---: | ---: |
| Chirp 3 HD, two voices | 33 of 52 | 32 of 52 | 29 of 52 |
| WaveNet, two voices | 34 of 52 | 33 of 52 | 31 of 52 |
| Kokoro 1.1, one voice | 24 of 26 | 19 of 26 | 21 of 26 |
| Kokoro 1.0, one voice | 14 of 26 | 9 of 26 | 9 of 26 |

For Google the difference is one syllable, so both ways are equal there, and the rule then says "as spoken". Kokoro needs it.

## Doubts that are left

Four syllables stay suspicious in both recordings. The owner is asked about them, mixed with four that nobody doubts:

| Voice | Phrase | Our model heard |
| --- | --- | --- |
| WaveNet A | 我喜**欢**机器学习 | `huàn` |
| WaveNet A | 你**得**听我的 | `gěi` |
| WaveNet A | 他长**大**了 | `dàn` |
| Kokoro 1.1 `zm_029` | 我喜欢机**器**学习 | `tì` |

One syllable was flagged for 34 of the 43 voices: 好, said alone. That is the check's fault, not theirs.

**A mistake of our own was found on the way.** The library read 长 in 路很长 as `zhǎng`. It is fixed: after a word of degree such as 很 it is `cháng`.

## The listening

It is a task in [Goldset](https://github.com/anton-dergunov/goldset): 23 screens, about 15 minutes.

- **12 screens** with one phrase each in four voices, women and men apart; a mark from 1 to 5 for each, and "something is wrong".
- **3 of them again** in the second half, to see how steady the marks are.
- **8 questions** about one syllable: is it said as written?

Voices have letters, in another order on each screen. All clips are equally loud and have the same silence at both ends.

## What was not checked

- **No native speaker has heard the voices.** The owner is a learner, so the marks say which voice is pleasant and clear, not which is most correct.
- **Natural rhythm and stress** are judged by ear only.
- **20 phrases** are few. A rare character may still be said wrong by a voice that is not told the pinyin.
- **CosyVoice 3 and IndexTTS** were not tried. They copy a voice from a recording, and there is none that we may use.
- **Google changes its voices without notice.** A recording is therefore kept once it is made.

## Data and versions

20 phrases: the examples of the page, characters with two readings, 一 and 不, chains of third tones, neutral tones, very short phrases. 43 voices, 1,394 recordings checked, and 80 more for the two readings. Kokoro 0.9.4 with `misaki` 0.9.4, `mlx-audio` 0.6.13, Google's `text:synthesize` on 29 December 2026. Apple M1, 16 GB: Kokoro needs 0.2 s for a phrase on the graphics chip and 0.6 s on the processor.

The text of the phrases was sent to Google, and no recording of a person.

## Reproduce

An ignored `.env` holds `CLOUDSDK_ACTIVE_CONFIG_NAME` (a gcloud configuration that is signed in), `SPEECH_COACH_GOOGLE_PROJECT` and `GOLDSET` (the path of its command).

```bash
R="uv run --env-file .env python experiments/reference-voice/reference_run.py"
$R speak --system wavenet --way spoken    # each system and way of config.json, also "mistake"
$R check && $R report                     # checks.jsonl, results.json
$R speak --system wavenet --way swapped   # and chirp3-hd, kokoro-1.1
uv run python experiments/reference-voice/readings.py

T="uv run --env-file .env python experiments/reference-voice/goldset_task.py"
$T build && $T push                       # publishes the listening
$T pull                                   # the answers, in labels.json
```

The recordings and the key that says which letter was which voice stay in the ignored `data/experiments/reference-voice/`. Without the key the answers cannot be read, so **do not build the task again before they are pulled.**
