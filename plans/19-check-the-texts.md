# Plan 19: Check every Chinese text

**Status:** Planned. **Depends on:** nothing. **Needs the owner:** at the end, and only for what stays open.

## Why

Everything Chinese in this repository was written by Claude or read by a program, and no native speaker has seen it. On 30 December 2026 a look at every character with several readings found a wrong one in 30 of the 3,267 phrases: 弹吉他 as `dàn`, 说中文 as `zhòng`. They had passed all tests. Wrong pinyin is worse than none, because the learner believes it, and the verdict is measured against it.

## Outcome

Every Chinese text that a user sees has been checked by at least two independent sources, or is on a short list of open cases. A number says how many mistakes such a check overlooks. New phrases go through the same check with one command.

## What there is to check

| What | Where | What can be wrong |
| --- | --- | --- |
| 3,267 phrases | `src/mandarin_speech_coach/data/phrases.txt` | the reading, the Chinese itself, the meaning |
| 181 words and 41 pairs of the guide | `web/src/guide/guide.json` | the reading, the meaning, whether the word shows the sound it stands for |
| The guide's explanations | the same file, `about`, `rules`, `sources` | statements about sounds and tones without a source, or not said by the source |
| Rules and examples | `docs/tones-and-pitch.md`, `tones.py`, `tests/` | a test that expects something wrong |

## What we know about the methods

- **One more program is not enough.** The small network [g2pM](https://github.com/kakaobrain/g2pM) found 14 of the 30 and raised 354 false alarms, 桌子 with a full `zǐ` for one. It overlooked 量体温, 睡不着 and 过得.
- **Cutting the text into words in another way does not help:** each variant broke as many phrases as it corrected ([numbers](../experiments/spoken-tones/README.md#characters-with-several-readings)).
- **The recordings are witnesses.** Gemini reads the characters itself and never sees our pinyin, so 6,510 recordings say how two other systems read our phrases.

## Steps

Write down first what counts as confirmed, and which source wins.

### 1. Readings

- [ ] **Mistakes made on purpose.** Put about 100 wrong readings into a copy: the 30 real ones, and others of the same kinds. Every method is measured by how many it finds and how many false alarms it raises. Without this, "nothing found" says nothing.
- [ ] **Ask several independent readers:** [g2pW](https://github.com/GitYCC/g2pW) (a BERT model, 99% on its authors' test), g2pM, and a large language model that gets only the characters. The entries of CC-CEDICT and an HSK word list with pinyin for whole words. Check the licences.
- [ ] **Ask the recordings.** For each character with several readings, compare the sound with each of them, as [`readings.py`](../experiments/reference-voice/readings.py) does for 长. If both Gemini voices agree against us, we are probably wrong. This needs no text source at all, and it is the strongest check for whole sentences. Easier with the model of [Plan 09](09-pinyin-model.md), which writes pinyin and not characters.
- [ ] **Judge only the disagreements,** each with a source: a dictionary entry with a matching meaning. Then correct the rule, not the phrase, and add a test.
- [ ] **Known open cases:**
  - 儿 is `er` in 一会儿 but `ér` in 一点儿, and neither is a syllable of its own there.
  - 谁 is mostly `shuí`, sometimes `shéi`. Speech has mostly `shéi`; find a source.
  - 喂 on the telephone is `wéi` in CC-CEDICT, and we accept only `wèi`.
  - 过 after a verb (去过, 吃过) and 来, 去, 上, 下 after one (看起来, 拿出来) are neutral in many textbooks. We accept that for some words and not for others.

### 2. Is it natural Chinese?

- [ ] **Does anybody say it?** Look for each phrase, or its parts of three or four characters, in text by native speakers: [Tatoeba](https://tatoeba.org/en/downloads) (CC BY, only sentences by native speakers) and subtitles. A phrase whose parts never occur is looked at first.
- [ ] **Two different language models** say, without seeing each other's answer, whether a native speaker would say it, in which situation, and what they would say instead. Mix in sentences known to be wrong and sentences by native speakers, to see what their judgement is worth. Drop a doubtful phrase, as Plan 11 says.

### 3. Meanings

- [ ] **Translate again without seeing ours,** from the Chinese only, with two systems. Compare the meaning, not the words. Look at the differences, and at everything with two meanings: 教, 干, 长.
- [ ] **Where Tatoeba has the same sentence,** compare with its translation.

### 4. The guide

- [ ] **Every statement and its source, side by side:** open the source and find the place that says it. No place, no statement.
- [ ] **Each word shows what it stands for:** its sound and tone as spoken, not only as written.

### 5. What stays open

- [ ] **A short list for a person.** If the steps above leave 50 cases and not 3,267 phrases, an hour with any educated native speaker is enough: a tutor, a language exchange partner, or a forum for learners. The question is easy to answer: "How do you read this? Would you say it?" Mix in some that are certain.

## Keep it that way

- [ ] The check runs with one command and only looks at what is new.
- [ ] A test compares the readings of the whole collection with a checked list in the repository. So a changed rule cannot change a phrase unseen.

## Done when

The mistakes made on purpose are found at a rate that is written in a report under `experiments/`, every real one is corrected with a test, and the open list is short enough for one hour with a native speaker.
