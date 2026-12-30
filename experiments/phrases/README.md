# Recording the phrases

**30 December 2026. Status: recorded and checked by program; the owner has listened to a tenth of the doubted ones.**

**3,244 of 3,267 phrases have a recording in both voices that Qwen heard as written, and all but one in at least one.** That took 8 hours and $5.37, counted by the script from the seconds of sound and Google's prices.

| | Kore | Charon |
| --- | ---: | ---: |
| In the app, heard as written | 3,246 | 3,264 |
| Of these, recorded before, for the guide | 184 | 181 |
| Good at the first, second, third take | 2,945, 103, 13 | 3,042, 37, 3 |
| Failed three times | 21 | 3 |
| First takes doubted: one syllable | 64 of 214 | 22 of 214 |
| two syllables | 30 of 879 | 12 of 880 |
| three and more | 44 of 1,990 | 10 of 1,992 |

- **Kore is weak at single words and good at phrases,** as the [words of the guide](../guide-words/README.md) had shown. Charon is better at both by this check.
- **So Charon is the default** since 30 December 2026. The owner likes both voices equally.
- **照得真好 first failed by our own fault,** in both voices: the library read 得 as `dé`. Since [that is corrected](../spoken-tones/README.md#characters-with-several-readings) both are in the app. The numbers of takes in this table are from before. The ear decides on the 24 failures.
- **A second program agrees,** if it hears several recordings at once: Whisper doubts 48 of 2,167 short ones and 35 of 3,978 longer ones ([below](#whisper-as-a-second-check)).
- **Google's limits:** 145 requests were refused (429), nearly all of Kore's model, and 57 of Charon's had no answer within 30 seconds, often several in a row. All went through later.

Every phrase of the [collection](../../src/mandarin_speech_coach/data/phrases.txt) is said by both Gemini voices, Kore and Charon, clearly and at their normal pace. [Slow ones, and new voices,](#slow-recordings-and-a-newer-model) are made in the same way.

## How a recording reaches the app

1. **Each voice says every phrase once,** with 7 seconds from request to request. After a refusal it waits 30 seconds, then twice as long each time.
2. **Qwen3-ASR writes down what it hears,** 40 takes at a time. A take is good if it has the same sounds with a possible tone, whatever the characters. Numbers may be digits, and 一点 may stand for 一点儿.
3. **A doubted phrase is said again,** at most twice, after all the others.
4. **A good take is given to the app at once.** What fails three times comes later, [with a mark](#what-the-app-does-with-it).

The run stops at its limit in dollars, which counts all runs together, and at once if Google refuses the login. It can be stopped at any time and goes on where it was.

## Whisper as a second check

**Alone, a short word gives Whisper too little to go by.** It writes “Punk” for 胖. So [`joined.py`](joined.py) joins up to ten recordings of one voice in random order, with half a second between them, and looks for the syllables of each in the text. This was the owner's idea.

| Of the recordings in the app, doubted by Whisper | Alone | Joined |
| --- | ---: | ---: |
| One syllable | 148 of 412 | 16 of 412 |
| Two syllables | 102 of 1,755 | 32 of 1,755 |
| Three and more | 0 of a sample of 75 | 35 of 3,978 |

- **It still hears tones:** in a trial, with the expected tone changed on purpose, only 51 of 612 passed.
- **A neutral syllable may have any tone,** because the character that Whisper writes for it has a full one: 宜 in 便宜.
- **It forgives a sound too many,** so it does not replace the check of each recording alone.

## The listening

**354 questions for the owner in Goldset,** the most doubtful first: the 24 failures and the 49 that Whisper doubts both ways, then the 219 that it doubts only alone and the 34 only joined. 28 that nobody doubts are mixed in: 24 on purpose, and 4 that became good when [readings of ours](../spoken-tones/README.md#characters-with-several-readings) were corrected.

Each question has two other voices to compare with, and the other Gemini voice unless that is doubted as well. A voice is offered if Qwen alone and Whisper joined both heard it right. What comes only as a makeshift is named "doubted too". Heard right by both, of the phrases in question:

| | Kokoro 52 | Kokoro 78 | WaveNet A | WaveNet C |
| --- | ---: | ---: | ---: | ---: |
| One syllable (128) | 12 | 22 | 108 | 109 |
| Two syllables (122) | 59 | 80 | 111 | 112 |
| Three and more (39) | 28 | 32 | 34 | 33 |

**The owner answered the first 37 and rejected 21 recordings.** The answers are in [`labels.json`](labels.json). They compare with other voices and are the impression of a beginner, not a proof.

| Doubted by | Answered | Rejected |
| --- | ---: | ---: |
| Qwen, three times | 10 | 6 |
| Whisper, alone and joined | 22 | 13 |
| Nobody | 5 | 2 |

- **The strong doubts are mostly right:** 19 of 32.
- **The checks overlook mistakes:** the owner rejected Charon's 卧室 and 可爱, which both programs wrote down correctly. Five answers are too few for a share. [Plan 20](../../plans/20-check-the-recordings.md) measures it.
- **Some mistakes come back in every take.** By what Qwen heard, Kore leaves out 子 in 电子邮件 all three times, and never says 存 in 海内存知己 clearly, so a fourth take would hardly help. Another voice does.
- **切 was judged by a wrong reading:** the answer came minutes before `qiè` was corrected to `qiē`. It stays rejected, because another voice says it.

## What the app does with it

`listen_task.py marks` turns checks and answers into one list, [`recordings.json`](../../src/mandarin_speech_coach/data/recordings.json), which the server reads.

- **Rejected is never played:** 22 recordings, and 7 of Kore's words in the guide. The voice that the owner named speaks instead: the other Gemini voice for 19, Kokoro 52 for two, WaveNet C for one.
- **Doubted is played with a mark, "not sure":** 179 recordings by Kore, 140 by Charon and one by Kokoro. The mark stays when the owner accepted the recording.
- **What failed three times and was not rejected is in the app too,** 18 recordings: the take that the owner chose, otherwise the first.
- **The notes were read by hand.** [`decisions.json`](decisions.json) says what each means. The stage stops at a note that nobody has read yet.

## Slow recordings, and a newer model

**Status: the trials are recorded, the whole run is not started.** Charon and Vindemiatrix of Gemini 3.8 say every phrase twice: slowly, with the direction `gentle` of the [pilot](../slow-speech/README.md), and at the normal pace like the recordings above, which stay. [Why these two](../slow-speech/README.md#a-newer-model). Two voices, so that the other one can be heard where one is wrong.

**The first trial, with Kore of 2.5 and Charon of 3.1, changed the voices.** Of 30 first takes Qwen doubted 6 by Kore and 1 by Charon. She said 床 twice in all three takes, and made up a sentence after 孩子.

45 random phrases by each voice of 3.8, those of one, two and more syllables equally often:

| | Charon, slow | Vindemiatrix, slow | Charon, clear | Vindemiatrix, clear |
| --- | ---: | ---: | ---: | ---: |
| First takes doubted by Qwen | 1 | 2 | 2 | 3 |
| Said twice | 0 | 0 | 0 | 0 |
| Never heard as written | 0 | 0 | 0 | 0 |
| Estimate for all 3,267 phrases, at the price of December 2026 | $2.05 | $2.30 | $1.70 | $1.80 |

- **Together about $8 and 19 to 22 hours.** Google lets about 12 requests a minute pass, for both voices together. From January 2027 the sound costs twice as much.
- **The doubts are mostly 词 and 图,** which Qwen hears as 此 and 土, the same sound in another tone, also from other voices. That may be a weakness of Qwen.

**Is a word that was said twice noticed?** 100 clear recordings were put twice in a row, with a pause of 0.35 seconds:

| | Qwen, each alone | Whisper, joined |
| --- | ---: | ---: |
| Found: one syllable | 39 of 40 | 21 of 40 |
| two syllables | 39 of 40 | 31 of 40 |
| three and more | 20 of 20 | 17 of 20 |
| Blamed among 100 single ones | not tried | 0 |

So Qwen finds repetitions during the run, and doubted the other two as well. Whisper stays the second check for wrong words. In Kore's trial it called one more word repeated, 西方, but its length speaks against that.

**A wrong sound can pass both:** in the pilot the owner heard a wrong last syllable in Kore's 你叫什么名字？, and both programs wrote it down as correct.

## What the check cannot say

- The recognizer writes characters and prefers common words, so a slightly wrong sound or tone can pass, and a rare word may be doubted for nothing.
- No native speaker has read the phrases or heard the recordings. The owner, a beginner, has looked through the list by its meanings.

## Reproduce

```bash
uv run --env-file .env python experiments/phrases/record.py run --limit 15   # --trial 30 for a trial
uv run python experiments/phrases/record.py report
uv run python experiments/phrases/joined.py --syllables 1 2               # and 3 99
uv run --env-file .env python experiments/phrases/record.py run --set slow clear-3.8 --limit 11
uv run python experiments/phrases/joined.py --set slow                   # and clear-3.8
uv run --env-file .env python experiments/phrases/listen_task.py record  # the voices to compare with
uv run --env-file .env python experiments/phrases/listen_task.py build   # then push, and pull
uv run python experiments/phrases/listen_task.py marks                   # what the app plays and marks
```

`listen_task.py` also needs what Whisper heard alone, in `data/phrases/whisper/`: `recognize.py whisper jobs.json` of the [test sets](../test-sets/README.md) writes it.

`results/` holds what the run wrote: every take with its cost, and what each recognizer heard, alone and joined. Everything is kept in the ignored `data/phrases/`: `takes.jsonl` (every paid request with its cost), `flac/` (every take, uncompressed) and `check-qwen.jsonl` (what was heard).
