# Plan 15: Sounds and tones explained

**Status:** In progress. **Depends on:** nothing open. **Needs the owner:** read the texts, listen to the recordings.

## Why

The app should not only test but also explain: what one should hear, and what to do with tongue, lips and voice. The letters of pinyin mislead: the `q` in 天气 is no English q, and `j` and `x` are no English j and x either. After the first use the owner could see *that* a syllable differed, but not *what to do* about it.

## Outcome

A reference inside the app, opened by a tap on a sound or a tone in the details of a syllable, or from the menu.

> **qì** = **q** + **i**, falling tone
> **q** Say "ch" as in "cheap" with the tongue tip down behind the lower teeth, lips spread, and a puff of air. Without the puff it is **j**. ▶ qī ▶ jī

## State, 29 December 2026

The form is there, with the first pages: j q x, zh ch sh, the five tones, the rules. **The owner has seen and likes them,** so the other texts can follow in the same form.

- **All texts and example words are in `web/src/guide/guide.json`,** and `tests/test_guide.py` holds them to the library. `content.ts` reads them, `Guide.tsx` shows them, `Mouth.tsx` draws. A letter without a text is simply no link yet.
- **Acervo's texts are a start, not a finished text.** For zh ch sh r they say "curled back". In Mandarin the tip is raised, not curled ([Li, Chen & Xiong](https://doi.org/10.1017/S0025100317000287) after Lee & Zee). The drawing of Wikimedia's series for "retroflex" has the same fault, so that tongue is our own.
- **Acervo's recordings are whole syllables too,** said by people. There is no bare `q` anywhere. All 54 are taken over, and the owner approved them there; `yo` and `weng` have none. Seven are in a higher voice, from another collection: bo1, dou4, ge1, ma2, ma4, xie4, xiong2. Use one of the others where it fits.
- **Example words are said by the reference voice,** made when somebody listens. [Plan 11](11-phrases.md) takes them from the guide.
- **The neutral tone:** textbooks put it highest after a third tone. In our averages it is low there, and level. The page says "level", and names the difference under "More".
- **The present speech model does not limit the words,** because Plan 09 replaces it.

## Steps

**Sounds**

- [x] **One page for a sound:** what to do, a check, a drawing, what it is confused with, words to try, and "More" for those who want to know it exactly.
- [x] j q x, zh ch sh.
- [ ] **The other initials:** r, z c s, b/p, d/t, g/k, h, then m f n l.
- [ ] **The finals,** under the full spelling of the library (`iou`, `uei`, `uen`), with three pages for the letter `i` (`i`, `i-zh`, `i-z`): ü and u, e, -n and -ng first. Find a source that teaches -n and -ng before writing about them. Also 儿 at the end of a syllable.
- [ ] **One page for a syllable:** any of the 411, put together from initial, final and tone, with what changes when they meet. `tests/data/pinyin_parts.json` lists them all; move it to the guide when the page needs it.
- [ ] **The table of all syllables,** initials against finals. A tap opens the syllable.
- [ ] **Spelling traps** at the place where they matter: `u` after j, q, x, y is ü; `iu` is iou; `ui` is uei; `un` is uen.
- [x] **A picture of the mouth** for j q x against zh ch sh.
- [ ] **Pictures** for z c s and h, from the same series.

**Tones**

- [x] **One page for each tone,** with the measured band of native speakers and the curve of the reference voice.
- [x] **The few rules that a learner needs:** third before third, 不, 一. Every reason of `tones.py` leads to a page.

**Both**

- [x] **Placement:** in the side column on a laptop, a sheet on a phone. A word can be tried, and one tap leads back to the phrase and its attempts.
- [ ] **Listening:** every example word once in the voice of the settings, slowly because of Google's limit (well under $1). The owner hears in Goldset the pairs, and whatever our model doubts. It is only a sieve.
- [ ] **A task for Acervo,** in its `docs/plans/`: the texts for zh ch sh r, as they are here once they are all checked. "Curled back" stays for the phonetic letters in general.
- [x] **`docs/design.md`** has a section on the guide. Keep its list of pages up to date.
- [ ] **`README.md`:** a line on the guide.
- [ ] A native speaker or teacher reads the texts when there is one.

## Tests

Every initial, final and tone has a description, a recording, a source and a credit. All 411 syllables lead to the right parts, `yu` and `wen` included. Every reason that `tones.py` can give leads to a paragraph or, on purpose, to the general one.

## Done when

The owner has looked up every sound that was heard differently in ten phrases, and says whether the pages told what to change.
