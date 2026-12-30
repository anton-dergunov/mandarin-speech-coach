# Plan 11: Phrases, and their recordings

**Status:** In progress. The phrases are written, and recorded clearly in both voices on 30 December 2026. **Its recordings have a deadline:** the owner's trial credits at Google end about the end of January 2027. **Depends on:** nothing open. **Needs the owner:** look through the phrases, agree to the cost, listen to a sample.

## Outcome

There is always something sensible to practise: "words with q", "tone 2 before tone 4", "something easy". Thousands of phrases, each spoken well, clear and slow, and heard at once. Today the page offers six examples in one menu.

## Decided by the owner, 29 December 2026

- **Many phrases, and good ones:** not dozens but thousands, so that every sound, syllable and tone is well represented. Any other phrase can still be typed, and is then spoken by the voice of the settings.
- **Record them in advance, while the credits last.** They are lost if unused. Later even small spending needs a reason, and recordings that are there play at once.
- **The best model needs no exclusive place:** other voices stay in the settings.

## A. The phrases

- [x] **What a phrase practises is computed,** not written by hand: its initials, finals, tones as spoken, tone pairs and length all come from `parse_phrase`. So any phrase can be found by any of them, and [Plan 16](16-progress.md) can ask for "phrases with q".
- [ ] **First the words that other plans need:** the examples and pairs of the guide, `words` in `web/src/guide/guide.json`, and the pairs of [Plan 14](14-difficult-sounds.md).
- [x] **The collection: 3,000 to 5,000,** now 3,267 in [`phrases.txt`](../src/mandarin_speech_coach/data/phrases.txt), from single words to sentences of about 15 characters. Written by Claude in portions, each checked by program. A minimum for each group, and the counts in a table:
  - **every initial,** those that are easily confused first: j q x, zh ch sh r, z c s, and the pairs with and without a puff of air, b/p, d/t, g/k;
  - **every final,** ü, e, -n and -ng first;
  - **every syllable in use,** in at least one common word. Rare ones may stay without: list them;
  - **tones in pairs:** 4 × 5 = 20 combinations, because mistakes depend on the neighbour. Third before third is said like second before third;
  - **pairs that differ in one sound:** the confusions listed in Plan 14;
  - **everyday phrases,** the largest group: what one really says.
- [ ] **Good before many.** Natural, useful, everyday words. A doubtful phrase is dropped, not kept for the count. No near copies of each other.
- [ ] **Easy to hard,** in three steps, by a rule that can be written down: number of syllables, how common the words are (a word list with an open licence), and how many of the confusable sounds are in it.
- [x] **One look by the owner,** by the English meanings: approved on 30 December 2026.
- [x] **Wrong readings of our library,** found by listing every character with several readings in the collection: one in each of 30 phrases, corrected [with tests](../experiments/spoken-tones/README.md#characters-with-several-readings). The recordings were right all the time, because Gemini reads the characters itself. [Plan 19](19-check-the-texts.md) checks all texts systematically.
- **The present model's missing characters do not matter for the choice** (the owner, 30 December 2026). It lacks many popular ones, such as 碗 and 蔬, and [Plan 09](09-pinyin-model.md) replaces it. Until then the page refuses such a phrase, so part C has to show it as one to listen to only.
- [ ] **Words from Acervo,** read through its export, as a small test of whether the two belong together.

## B. The recordings, before the credits end

**Only Gemini costs money, and Gemini was preferred.** [Prices](../docs/models-and-data.md#googles-voices): WaveNet and Chirp 3 have a free amount every month, so they can wait.

| Estimate for 5,000 phrases in both Gemini voices | Sound | Cost |
| --- | ---: | ---: |
| Clear | 8 hours | $11 |
| Clear and slow | 21 hours | $28 |
| The same, with a fifth made again | 25 hours | $34 |

About $100 is left, shared with the owner's other projects. **Limit: $40.** The script counts, and stops there.

- [ ] **Slow recordings of their own,** if they are worth it. The page can stretch any recording to 0.75× and 0.5×. To the owner that does not sound metallic, but a little artificial (29 December 2026).
  - Find a direction that makes Gemini slow *and* natural. The owner has used this API: asked to, it does speak slower, but the character of the voice or the pronunciation may change.
  - Then compare on ten phrases, blind in Goldset: stretched against really slow. Do the tones stay? 很好 must not become two separate words, which would lose its `hén hǎo`.
  - If the voice changes, its range for the pitch curves has to be measured again.
  - Do not change `PROMPT` for the clear ones: their recordings would no longer be found.
  - **Then exactly like the clear ones** (the owner, 30 December 2026): every phrase in both voices, checked by Qwen and by Whisper on several joined into one clip, doubts said again, and the same marks. Expected from the numbers above: about 1.6 times as much sound as the clear ones, so about $9, and again about 8 hours, because Google's limit counts requests. A pilot comes first, and the owner agrees to the amount.
- [x] **Into the store of the app,** `References`, so that the page finds them without knowing about this plan. The slow ones need a pace that the store can tell apart.
- [ ] **Keep the uncompressed originals too,** as FLAC, outside the app: 216 MB in `data/phrases/flac/`. These recordings cannot be made again for nothing.
- [x] **Check every recording** by program, in two ways: by Qwen, whose doubts were said again, twice at most, and by Whisper on [several joined into one clip](../experiments/phrases/README.md#whisper-as-a-second-check), whose doubts go to the owner. Not by our model, which is no use for single syllables.
- [x] **The owner listens to what is still doubted:** 37 of 354 questions answered on 30 December 2026, 21 recordings rejected ([report](../experiments/phrases/README.md#the-listening)). The rest is [Plan 20](20-check-the-recordings.md).
- [ ] **Act on the answers.** Decided by the owner on 30 December 2026: do not hold recordings back, but say honestly what they are.
  - **What the owner rejected is never played again.** The voice that the owner named speaks instead. Deleting the file is not enough: the page would ask Google, and play a new recording that nobody checked. So the app needs a list of rejected recordings, which `listen_task.py` makes from `labels.json`.
  - **What failed three times and was not rejected comes into the app too,** with a mark: the take that the owner chose, or else the first one.
  - **A mark, "not sure",** on every recording that a program doubted. It stays when the owner accepted the recording, because a beginner's ear is an impression and not a proof.
  - **Everything synthetic says "AI",** also on the practice page. The guide does it already. A recording without a mark is not a proven one, and the page should not suggest that.
  - Reporting a bad recording from the page [comes later](20-check-the-recordings.md).
- **Known limits of the check:**
  - Another character with the same sound is no mistake, so the texts are compared as pinyin, with tones.
  - Whisper writes what makes sense, so it can find missing, added or replaced words, but a wrong tone may pass. Tones need our pitch curves and the owner's ear.
  - Gemini speaks a phrase differently each time, and [one of two](../experiments/reference-voice/README.md#what-was-not-checked) recordings of 你得听我的 was doubtful.
  - In slow speech our model writes one long vowel twice. Such an added syllable is no mistake.
  - Acervo heard Gemini read its direction aloud, 3 times in 2,032.
  - Our check cannot hear another reading of the same character. The method of [`readings.py`](../experiments/reference-voice/readings.py) can, for phrases with such characters.
- [x] **Pilot with 30 phrases** in both voices: 4 cents, 2 of 60 first takes doubted, no refusal. The owner agreed to $15 for all clear recordings.
- [x] **All of them,** for $5.37 in 8 hours, with [`record.py`](../experiments/phrases/README.md). The run can stop and continue, keeps to Google's limit, and uses only the login of the [README](../README.md#reference-voices).
  - **The limit is low:** about 8 recordings a minute, so 10,000 take about 21 hours. The quota says 5 a minute for `gemini-2.5-flash-tts` (`global_generate_content_requests_per_minute_per_project_per_base_model`), but about 8 pass. Charon's model records beside it at the same pace.
- [ ] **A backup,** outside this computer. The owner prefers git (30 December 2026), or else a disk at home, once the listening is done. The uncompressed originals are 216 MB. In this repository everybody who clones it would download them, for ever, so better in a repository of their own.
- [ ] **Afterwards:** does the owner's free Gemini key, of another account, offer the same voice? How many requests a day, on what terms? Then single phrases could still be made for nothing.

### Learned from the first 181 recordings

The example words of the guide, each said once by Gemini Kore on 29 December 2026.

**The limit (429)**

- One request every 5 seconds: 16 of 180 were refused, and every one went through after a wait of 30 seconds. So wait about 7 seconds between requests, and 30 after a refusal.
- `google_voices.speak` tries again after one second. That helps with a passing error, not with a limit per minute: the script needs its own wait around it.

**The store**

- **`References.get` hides a failure:** when Google refuses, or its recording is rejected, it stores the local voice and returns that. Right for the page, wrong here. Give `References` a `speak` of your own that waits, and raises something other than `VoiceError` when it gives up. Then check that `voice` of the result is the one you asked for.
- It finds what is already there, so a run that stopped can simply be started again.
- It keeps one recording for a phrase. Make second takes in another folder, compare, then copy the better one: the `.ogg` first, the `.json` last. A browser that has played the old one keeps it for a year, so choose the take before the page can play it.

**Poor recordings**

- **Two were plainly broken:** for 老师 Gemini made up a whole sentence of 4.6 seconds, and 下 was cut off after 0.25. The store now refuses such lengths. The bounds are wide, so a single wrong or added syllable still passes.
- **Qwen3-ASR is the better check, our model is no use for single syllables:** ours doubted 90 of 181, Qwen 32. `recognize.py qwen` runs it; all 181 took a minute and a half.
- **Another take often helps:** of 33 poor or doubted recordings, 19 were heard as written in the second take and 4 more in the third ([report](../experiments/guide-words/README.md)).
- **Prefer words to single characters:** Qwen doubted 29 of 139 single characters, but only 3 of 42 longer words. Part of that is the recognizer, which has no context to go by.
- **Kore, our default, is the weakest of Google's voices for single words:** 63 of 83 heard as written in the first take, against 76 for Gemini 3.1 Charon, 73 for WaveNet C and 66 for Chirp 3 Charon. Over all 181 words of the guide it is 149 against 170. Both are recorded. The owner's ear agrees: beside the others, Kore was rejected for 7 of 22 words and 5 of 41 pairs. So for single words record Charon too, and let the check choose. For phrases Kore stays the best.
- **What the recognizer passes can still be bad:** the owner rejected 3 of 12 words, and 5 pairs, most of which it had heard right.
- **Never let Kokoro say a single syllable:** the recognizer heard 20 of 83 as written, against 73 for WaveNet C. In phrases it is as good as Gemini.
- **Nothing has checked the tones yet.** Qwen writes characters, and `melody.tone` is the closest of the *accepted* tones, so it never disagrees. To check a tone, compare the curve with the shapes of all tones.

**Open for the owner:** the exact day on which the credits end, and where the recordings live for good. A public dataset, for example on Hugging Face, would also serve other users. Read Google's terms on sharing generated speech first.

## C. On the page

- [ ] **Choosing:** the menu becomes a panel. First what to practise (a sound, a tone pair, everyday), then the phrases from easy to hard. "Next" goes to the following phrase without opening it again.
- [ ] **Slower:** 0.75× and 0.5× stretch the sound today. Where there is a slow recording, play that instead.
- [ ] **Own phrases:** type or paste, keep, delete. They appear under the sounds that they contain, like all others.

## Left out

Points, streaks, levels to unlock, reminders. A course.

## Tests

Every shipped phrase passes the program's check of characters, pinyin and tones, and there are no doubles. Every initial, final and tone pair has its phrases. What a phrase practises is right for examples such as 你好 (2-3, not 3-3). The run stops at its limit, continues where it stopped, and pays for nothing twice.

## Done when

The owner can practise one chosen sound for ten minutes without typing a phrase, and hears every phrase of the collection at once, without a network.
