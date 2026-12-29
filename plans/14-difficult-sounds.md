# Plan 14: Difficult sounds

**Status:** Planned. **Depends on:** [05](05-practice-page.md), [06](06-reference-voice.md) for playback; the checking is better with [09](09-pinyin-model.md). **Needs the owner:** say which sounds are hard, and try the pages.

## Why

Tones are not the only difficulty. Some letters of pinyin stand for sounds that English and most European languages do not have, and the letters mislead: the `q` in 天气 is no English q, and `j` and `x` are no English j and x either. Teachers mark few of these as wrong in [OMPAL](../docs/models-and-data.md#speech-of-learners), under 2% of the consonants, but that says little about a single learner, and nothing about *how to make* the sound.

## Outcome

From any syllable on the practice page, one tap leads to its sounds: how each is made, what it is close to and how it differs, a recording, the sound it is confused with, and a few words to try at once.

> **q** in `qì`. Say a t that opens into a soft "sh", with a puff of air. Tongue tip down behind the lower teeth, lips spread. Without the puff it is **j**. ▶ qī ▶ jī

## Steps

**The guide** (needs no model)

- [ ] **Which sounds?** The owner names the hard ones. Start with those and with the usual groups: j q x, zh ch sh r, z c s, ü and u, e, -n and -ng, and the two sounds written `i` in `zi` and `zhi`.
- [ ] **Take over Acervo's sound guide** (`web/src/ipa/`: `symbols.json`, `pinyinParts.ts`, the recordings): each initial and final with its sound, how it is made, the nearest English sound. Its recordings come from many people under open licences; keep the credits with them. Check each by ear.
- [ ] **A picture of the mouth** where words are not enough, above all for j q x against zh ch sh. Look for drawings under an open licence before drawing any.
- [ ] **Spelling traps** at the place where they matter: `u` after j, q, x, y is ü; `iu` is iou; `ui` is uei; `un` is uen.
- [ ] **Sources.** Every description names one. A native speaker or teacher reads the texts when there is one.

**Telling two sounds apart**

- [ ] **Listening first:** ▶ one of two words that differ in one sound (七 qī, 鸡 jī), which was it? Who cannot hear a difference can hardly make it. Reference voice of Plan 06, more than one voice if possible.
- [ ] **Then saying it:** the same pairs on the practice page. The pairs that learners confuse: zh/j, ch/q, sh/x, z/zh, c/ch, s/sh, j/q and the other pairs with and without a puff of air, r/l, ü/u, -n/-ng.

**Checking what was said**

- [ ] **Measure first how far a model can be trusted here.** The ready-made one repairs sounds from the context: with a synthetic voice in 今天天气很好 it heard j and x in place of q, but c passed as q (29 December 2026). Say each pair with a synthetic voice in the wrong place, count what is noticed, for the ready-made model and for that of Plan 09, in a short word and in a phrase.
- [ ] **What is not heard reliably is not judged.** The page then offers listening and comparing only, and says so.

## Tests

Every initial and final has a description, a sound, a source and a credit; every syllable of the word list leads to the right sounds, `yu` and `wen` included.

## Done when

The owner has worked on the sounds that were named as hard, and says whether the pages helped. The table of noticed and missed pairs is in `experiments/`.
