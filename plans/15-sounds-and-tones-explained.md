# Plan 15: Sounds and tones explained

**Status:** Planned. **Depends on:** nothing open. **Needs the owner:** read the texts, listen to the recordings.

## Why

The app should not only test but also explain: what one should hear, and what to do with tongue, lips and voice. The letters of pinyin mislead: the `q` in 天气 is no English q, and `j` and `x` are no English j and x either. After the first use the owner could see *that* a syllable differed, but not *what to do* about it.

## Outcome

A reference inside the app, opened by a tap on a sound or a tone in the details of a syllable, or from the menu.

> **qì** = **q** + **i**, falling tone
> **q** Say "ch" as in "cheap" with the tongue tip down behind the lower teeth, lips spread, and a puff of air. Without the puff it is **j**. ▶ qī ▶ jī

## Steps

**The example words come from [Plan 11](11-phrases.md),** spoken by the reference voices, clear and slow. They are written down there first, because the recordings have a deadline. The sounds alone still come from Acervo's guide: a voice that reads characters cannot say a bare `q`.

**Sounds**

- [ ] **Take over Acervo's sound guide** (`web/src/ipa/`: `symbols.json`, `pinyinParts.ts`, the recordings): 21 initials and 40 rows for finals, each with its IPA, how it is made, the nearest English sound and a recording. The recordings come from many people under open licences; keep the credits with them and show them in the app. Check each by ear.
- [ ] **One page for a sound:** how to make it, what it is close to and how it differs, a recording, the sounds it is confused with side by side, words to try at once. All initials first, those that are easily confused before the others: j q x, zh ch sh r, z c s, and b/p, d/t, g/k. Then the finals: ü and u, e, -n and -ng, and the two sounds written `i` in `zi` and `zhi`.
- [ ] **One page for a syllable:** any of the 411, put together from initial, final and tone, each leading to its own page, with what changes when they meet. The library cuts syllables already; `tests/data/pinyin_parts.json` lists them all.
- [ ] **The table of all syllables,** initials against finals, to look around in. A tap opens the syllable.
- [ ] **Spelling traps** at the place where they matter: `u` after j, q, x, y is ü; `iu` is iou; `ui` is uei; `un` is uen.
- [ ] **A picture of the mouth** where words are not enough, above all for j q x against zh ch sh. Look for drawings under an open licence before drawing any.

**Tones**

- [ ] **One page for the tones:** the five with the contours that the practice page draws, the measured shape of native speakers, how each one feels ("as in a firm *No!*"), a recording.
- [ ] **The few rules that a learner needs,** each with an example to hear: third before third; the third tone is mostly just low; 不 and 一; the neutral tone, whose height depends on the tone before it. The rest of the rules in `tones.py` are for rare cases: one sentence says that there are more, and links to [tones and pitch](../docs/tones-and-pitch.md).
- [ ] **From a changed tone to its rule:** "third before third" in the details leads to that paragraph.

**Both**

- [ ] **Placement:** at the side on a laptop, a sheet on a phone. The attempt stays visible or is one tap away, and the page can be used without having recorded anything.
- [ ] **Sources.** Every description names one, and no rule is stated without one. A native speaker or teacher reads the texts when there is one.

## Tests

Every initial, final and tone has a description, a recording, a source and a credit. All 411 syllables lead to the right parts, `yu` and `wen` included. Every reason that `tones.py` can give leads to a paragraph or, on purpose, to the general one.

## Done when

The owner has looked up every sound that was heard differently in ten phrases, and says whether the pages told what to change.
