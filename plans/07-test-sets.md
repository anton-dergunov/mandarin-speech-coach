# Plan 07: Test sets for judging

**Status:** Planned. **Depends on:** [04](04-pitch-per-syllable.md). **Needs the owner:** about 60 short recordings, one sitting.

## Outcome

Before any model is trained, it is fixed how a verdict is judged: which recordings, which numbers, and what counts as good. One command scores any system.

## The sets

| Set | Says | Size |
| --- | --- | --- |
| **[OMPAL](../docs/models-and-data.md#speech-of-learners)** | Do verdicts agree with teachers? | 19,775 characters, 2,567 wrong tones |
| Native speech: OMPAL's 82 sentences, 500 of AISHELL-3 (speakers never used for training), 500 of CSMSC | How often is correct speech called wrong? | roughly 15,000 syllables |
| Native speech **at normal speed**, not read slowly | Does the app blame people who simply speak fluently? | about 300 phrases |
| The owner: 30 phrases said as well as possible, 30 with **one mistake on purpose**, chosen beforehand | Does it work for this voice, this phone, this room? | 60 |
| LATIC | A second opinion on other mother tongues | if its terms allow |

A mistake made on purpose has a known answer, so no linguist is needed. A learner may still miss the intended tone, so the 30 are listened to again, and unclear ones are dropped.

## Steps

- [ ] **Fetch and read** OMPAL (CC BY 4.0, about 250 MB, into the ignored `data/`). Its text is in traditional characters: convert, and check every character that changes. Repeat the [counts](../docs/models-and-data.md#what-ompal-contains) and the agreement of the teachers, this time as a script that stays.
- [ ] **Split by speaker:** 23 learners for development, 23 for the final test. There are only 84 sentences, so the same ones occur in both halves; say so in every report.
- [ ] **Native speech at normal speed.** The commonest complaint about [Ear](../docs/similar-projects.md#closest-to-our-goal) is that native speakers are marked wrong unless they over-enunciate, and our other native sets are read speech too. Look for an open corpus of conversation whose licence allows it. If there is none, speed up read speech by 1.25 and 1.5 without changing the pitch, and say in the report that this is only a substitute: real fast speech also slurs sounds.
- [ ] **Three groups of tones:** all three teachers say right, all three say wrong, they disagree. The headline uses the first two. The third shows whether "unsure" falls where people are unsure too.
- [ ] **Numbers,** for tone, consonant and vowel apart:
  - mistakes found when 5 of 100 correct syllables are called wrong (for tones; 1 of 100 for the others);
  - area under the ROC curve, which needs no threshold;
  - on native speech, false alarms by speed (syllables per second) and by length of the phrase;
  - **third tones called second,** apart for third tones inside a phrase and at its end. Third tones that are really said as second (before another third) do not count;
  - the same per learner, because an average hides a voice for which the app is useless;
  - **confidence intervals, drawn by speaker**, not by syllable.
- [ ] **One teacher as the yardstick:** for tones 57% found at 4.5% false alarms, on the cases in which the two others agree. Compute the systems on the same cases.
- [ ] **Baselines:** the difference between heard and target (Plan 01), the expected shapes (Plan 04), and the probability that the baseline model gives to the target. The last is the classic "goodness of pronunciation".
- [ ] **One more baseline: a ready model that writes pinyin with tones,** [snu-nia-12](https://huggingface.co/snu-nia-12/wav2vec2-large-xlsr-53_nia12_phone-pinyin_chinese). It has the same units as our Plan 09, so it shows before any training what such a model can reach. It has no licence and no model card, so we do not know what it was trained on: ask the authors, use it only for this comparison, publish the numbers but not the weights. They come as a pickle file, so load them with `weights_only=True`.
- [ ] **Say the same ten phrases to three apps** ([list](../docs/similar-projects.md)), if the owner wants to.

## Done when

The report shows the baselines beside one teacher, the test half has not been used for any decision, and the rule for [Plan 08](08-tone-classifier.md) is confirmed or changed **before** it starts.
