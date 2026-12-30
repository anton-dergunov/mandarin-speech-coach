# Which voice should a learner copy?

**Status:** done, 29 December 2026.

**Afterwards, 30 December 2026: the default is now Gemini 3.1 "Charon".** Over [3,267 phrases](../phrases/README.md) it said fewer wrong syllables than Kore, and the owner likes it as much. This report is from before.

**Google's Gemini 2.5 "Kore" wins the listening. Without Google the local Kokoro 1.1 `zm_052` speaks.** The owner compared eight voices from four systems without knowing which was which, and then two more local ones. `zm_052` comes from that [second listening](#a-slower-local-voice), where it beat `zm_029`. It and the eight of the first listening stay available:

| Voice | Runs | Average mark, 1 to 5 | Average place on its screen | Seconds per syllable |
| --- | --- | ---: | ---: | ---: |
| **Gemini 2.5 Kore**, woman | cloud | **5.00** | 1.0 | 0.36 |
| **Kokoro 1.1 `zm_029`**, man | on the computer | **4.33** | 1.9 | 0.26 |
| WaveNet C, man | cloud | 4.00 | 2.2 | 0.22 |
| Gemini 3.1 Charon, man | cloud | 4.00 | 2.3 | 0.31 |
| Kokoro 1.1 `zf_078`, woman | on the computer | 3.00 | 2.3 | 0.29 |
| WaveNet A, woman | cloud | 2.17 | 3.0 | 0.22 |
| Chirp 3 Charon, man | cloud | 2.83 | 3.6 | 0.24 |
| Chirp 3 Kore, woman | cloud | 1.50 | 3.7 | 0.24 |

Six screens for each voice, first showings only. Women and men were never on one screen.

- **It is a narrow pass.** Kore leads `zm_029`, the best local voice of this listening, by 0.67 marks, and the owner's marks for a repeated screen differ by 0.5 on average. A smaller lead would have made the local voice the default. Among the women Kore was first on all six screens.
- **Slow and clear wins.** That is what the owner says about the choice, and among the women the order of the marks is nearly that of the pace.
- **Chirp 3 is last for a fault of ours,** see [below](#chirp-3-must-not-be-told-the-pinyin). It now reads the characters itself, and nobody has listened to that yet.

**Two more things are settled:**

- **A voice that can be told the pinyin says what it is told,** also where a character has two readings. So 了 cannot become `liǎo` by a bad guess of the system.
- **We send the tones as spoken** (`ni2 hao3`), not those of the dictionary (`ni3 hao3`).

## What was compared

| System | Told our pinyin | Best woman | Best man | |
| --- | --- | ---: | ---: | --- |
| Kokoro 1.1-zh | yes | 1 (`zf_078`) | 1 (`zm_029`) | listened to |
| Google WaveNet | yes | 3 (A) | 0 (C) | listened to |
| Google Chirp 3 HD | yes | 2 (Kore) | 3 (Charon) | listened to |
| Google Gemini 2.5 and 3.1 | no | 0 (2.5, Kore) | 0 (3.1, Charon) | listened to |
| Kokoro 1.0 | yes | 9 | 6 | **out** |
| Qwen3-TTS 1.7B, 8 bit | no | 10 | 26 | **out** |

The numbers are suspicious syllables in the first recording of 20 phrases, about 107 syllables. The limit is 5.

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

## Chirp 3 must not be told the pinyin

The owner marked "something is wrong" five times. Three were long phrases of Chirp 3, with the remark that something extra was said at the beginning. That is so: before 明天我想跟老师一起去北京看电影 Charon speaks four syllables without a meaning, and Kore seven.

| Recordings with added syllables | Told the pinyin as spoken | As in the dictionary | Characters only |
| --- | ---: | ---: | ---: |
| Chirp 3 HD, four voices | **17 of 80** | **16 of 80** | **0 of 80** |
| WaveNet, four voices | 1 of 80 | 1 of 80 | 2 of 80 |
| Gemini, four voices | – | – | 4 of 80 |

- **Our check had counted these syllables, but no rule used the number.** So these voices came to the listening although they should not have.
- **Not every added syllable is one.** Where a voice speaks slowly, our model writes a long vowel twice: 五五 in 请你给我五本书 said by Gemini.
- The two others marked wrong are 好 alone, by `zf_078` and WaveNet A. In WaveNet's our model hears nothing at all.

## A slower local voice?

**Kokoro is not slowed down.** It can be asked for another pace, but then says less correct syllables. The rule, written before: a pace with more flagged syllables than its own is out.

| Pace | `zf_078`: flagged | seconds per syllable | `zm_029`: flagged | seconds per syllable |
| --- | ---: | ---: | ---: | ---: |
| 1.0 | **2** | 0.29 | **1** | 0.26 |
| 0.9 | 4 | 0.32 | 2 | 0.30 |
| 0.8 | 8 | 0.38 | 6 | 0.36 |
| 0.65 | 6 | 0.46 | 8 | 0.46 |

- It draws out the last syllable until its tone sinks: `shī` in 老师 ends low. At 0.8 one recording loses three syllables.
- The slow speech itself is not the reason: Gemini Kore is as slow as 0.8, with no flag.
- The pace of 0.9 was added after the slower two had failed. The two voices were chosen for few flags at their own pace, which favours that pace a little.

**A voice that is slow by nature** might do better. A second listening compared the two slowest men that the check allowed with `zm_029` and Gemini Charon: 12 screens, two of them repeated, and 16 questions about one syllable. The rule is `slow_voices` in [`config.json`](config.json), the answers are in [`labels-slow.json`](labels-slow.json).

| Voice | Average mark, 1 to 5 | Average place on its screen | Seconds per syllable |
| --- | ---: | ---: | ---: |
| **Kokoro 1.1 `zm_052`** | **4.6** | **1.75** | 0.29 |
| Kokoro 1.1 `zm_029` | 4.3 | 2.40 | 0.26 |
| Gemini 3.1 Charon | 4.3 | 2.50 | 0.31 |
| Kokoro 1.1 `zm_080` | 3.7 | 3.35 | **0.36** |

- **`zm_052` is now the first local voice.** The owner gave the repeated screens exactly the same marks, so any lead counts by the rule, and heard every doubtful syllable of `zm_052` as written.
- **The slowest voice came last,** so slow alone does not win. To the owner `zm_080` sounds strained and unnatural, like somebody who has shouted a lot. It is not slowed down by program. It is not offered.
- **`zm_052` is not always better:** in 我喜欢机器学习 it got a 2, the lowest mark of this listening.
- **It was never on one screen with Gemini Kore.** Its 4.6 and Kore's 5.00 come from different listenings, so they do not show how far apart the two are. If they could be compared, the lead of 0.4 would be smaller than the 0.5 by which the owner's marks varied in the first listening, and by the first rule the local voice would then be the default.
- **Kore stays the default.** Afterwards the owner heard both in the app, knowing which was which, and found Kore clearer and crisper, with Kokoro second.

## How they are stored

**Ogg Opus at 64 kbit/s,** 22 KB for a phrase, made here from Google's uncompressed sound. For the ear half of that is enough, as an earlier blind test of the owner's showed for [Acervo](https://github.com/anton-dergunov/acervo-llm-dictionary). The pitch needs more. 20 phrases of Gemini Kore, 104 curves, against the original:

| | KB per phrase | 95% of the points within | Curves that differ by over 0.5 semitones |
| --- | ---: | ---: | ---: |
| 51 kbit/s | 15 | 0.56 semitones | 10 |
| **64 kbit/s** | **22** | **0.18** | **5** |
| 96 kbit/s | 32 | 0.07 | 3 |
| The original, shifted by 3 ms | – | 0.81 | 14 |

The last row is how much the measuring itself varies. What was heard was the same in every phrase, and the times differed by at most 16 ms.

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

Four syllables stayed suspicious in both recordings. The owner was asked about them, mixed with four that nobody doubts, and **heard all eight as written**:

| Voice | Phrase | Our model heard |
| --- | --- | --- |
| WaveNet A | 我喜**欢**机器学习 | `huàn` |
| WaveNet A | 你**得**听我的 | `gěi` |
| WaveNet A | 他长**大**了 | `dàn` |
| Kokoro 1.1 `zm_029` | 我喜欢机**器**学习 | `tì` |

One syllable was flagged for 34 of the 43 voices: 好, said alone. That is the check's fault, not theirs.

**A mistake of our own was found on the way.** The library read 长 in 路很长 as `zhǎng`. It is fixed: after a word of degree such as 很 it is `cháng`.

## The listening

The first one was a task in [Goldset](https://github.com/anton-dergunov/goldset): 23 screens. The answers are in [`labels.json`](labels.json).

- **12 screens** with one phrase each in four voices, women and men apart; a mark from 1 to 5 for each, and "something is wrong".
- **3 of them again** in the second half, to see how steady the marks are.
- **8 questions** about one syllable: is it said as written?

Voices have letters, in another order on each screen. All clips are equally loud and have the same silence at both ends.

## What was not checked

- **No native speaker has heard the voices.** The owner is a learner, so the marks say which voice is pleasant and clear, not which is most correct.
- **Natural rhythm and stress** are judged by ear only.
- **The owner's marks may mean different things on different screens.** The places on each screen do not depend on that, and give nearly the same order.
- **20 phrases** are few. A rare character may still be said wrong by a voice that is not told the pinyin.
- **CosyVoice 3 and IndexTTS** were not tried. They copy a voice from a recording, and there is none that we may use.
- **Gemini speaks a phrase differently each time.** The first recording of 你得听我的 by Charon was right, a later one had two syllables that our model doubts.
- **Google allows only a few requests a minute** for `gemini-2.5-flash-tts`: in our project the eighth phrase within half a minute was refused (429). The local voice then speaks.
- **Google changes its voices without notice.** A recording is therefore kept once it is made.

## Data and versions

20 phrases: the examples of the page, characters with two readings, 一 and 不, chains of third tones, neutral tones, very short phrases. 43 voices, 1,520 recordings checked, 120 of them slower ones, and 80 more for the two readings. Kokoro 0.9.4 with `misaki` 0.9.4, `mlx-audio` 0.6.13, Google's `text:synthesize` on 29 December 2026. Apple M1, 16 GB: Kokoro needs 0.2 s for a phrase on the graphics chip and 0.6 s on the processor.

The text of the phrases was sent to Google, and no recording of a person.

## Reproduce

An ignored `.env` holds the [Google login](../../README.md#reference-voices) and `GOLDSET` (the path of its command). `uv sync --extra voice` installs Kokoro for the slower recordings.

```bash
R="uv run --env-file .env python experiments/reference-voice/reference_run.py"
$R speak --system wavenet --way spoken    # each system and way of config.json, also "mistake"
$R check && $R report                     # checks.jsonl, results.json
$R pace && $R check && $R report          # the local voices, slower
$R speak --system wavenet --way swapped   # and chirp3-hd, kokoro-1.1
uv run python experiments/reference-voice/readings.py

T="uv run --env-file .env python experiments/reference-voice/goldset_task.py"
$T build && $T push                       # publishes the listening
$T pull                                   # the answers, in labels.json
$T build --task slow                      # the second listening; push and pull likewise
```

The recordings and the key that says which letter was which voice stay in the ignored `data/experiments/reference-voice/`. Without the key the answers cannot be read, so `build` never replaces one.
