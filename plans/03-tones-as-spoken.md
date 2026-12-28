# Plan 03: Tones as spoken

**Status:** Planned. **Depends on:** [01](01-core-library.md). Independent of 02. **Needs the owner:** no.

## Outcome

For any phrase, the library gives each syllable its dictionary tone and the tone or tones that a speaker would really use, with the reason: "third before third", "不 before a fourth tone", "neutral in this word".

This is the base of everything that compares: with the wrong expectation the app would correct people who are right ([why](../docs/tones-and-pitch.md)).

## Steps

- [ ] **Experiment first:** `experiments/spoken-tones/` compares rules with CSMSC's labels, which give tones as spoken. Repeat the [preliminary numbers](../docs/tones-and-pitch.md#how-to-know-which-tones-are-expected) (91.9%, 92.8%, 95.2%). Split the 10,000 sentences: 2,000 to work with, the rest for one final measurement.
- [ ] **Read the errors before writing rules.** Of the syllables that still differ, how many are other readings of a character (了, 得, 地, 长), neutral tones, long chains of third tones, foreign names, mistakes in the labels?
- [ ] **Neutral tones** from CC-CEDICT, which marks them (`xi3 huan5`). Its licence is CC BY-SA 4.0: ship only a derived list, with credit and the same licence, or look for another source.
- [ ] **Rules:** 一 and 不; third-tone chains by word grouping, with more than one accepted answer where speakers differ; no change across punctuation; half third as a *shape*, not as another tone.
- [ ] **Ways out:** a phrase of our own list can state its tones by hand, and that wins.
- [ ] Put it into `Analysis`, and compare the heard tones with the accepted ones.

## Numbers

Share of syllables whose label is among the accepted tones, over all and by group (third before third, 一, 不, neutral). Because more accepted answers always look better, also report **how often more than one is accepted**, and the score of the first answer alone.

**Target:** 97% for the accepted set, with more than one answer on at most 5% of the syllables. It is a guess: reading the errors may show that the labels do not allow it, and then the report says so.

## Tests

A table of phrases with the expected answer and reason: 你好, 我喜欢, 展览馆, 我很好, 不是, 不好, 一个, 一起, 第一, 看一看, 谢谢, 东西 (thing, and east and west), 你好，我很好.

## Limits known now

One professional speaker from the north, reading. Learners copy other voices, and southern speakers use fewer neutral tones. So the app should accept a full tone where a neutral one is expected, or at most mention it.

## Done when

The report is in the index, the tests pass, and the numbers in `docs/tones-and-pitch.md` are replaced by the final ones.
