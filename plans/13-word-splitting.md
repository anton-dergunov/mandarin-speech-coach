# Plan 13: Words that the tone rules do not know

**Status:** Planned, small. **Depends on:** nothing open; best before [11](11-phrases-and-progress.md), which chooses everyday phrases. **Needs the owner:** no.

## The problem

In 今天天气很好 the library accepts a neutral tone for the 天 of 天气, with the reason "often neutral when repeated". So a wrong tone there would pass, and the learner is shown a wrong reason.

**Cause:** `split` in `tones.py` knows only the words of `pypinyin`'s phrase list and our corrections, and neither has 今天 or 天气. The phrase falls apart into 今, 天, 天, 气, and two equal words of one character count as a repetition, as in 想想.

## What is known

Looked up on 28 December 2026.

- **Many everyday words are missing:** 16 of 31 that were tried, among them 今天, 明天, 每天, 学习, 老师, 现在, 工作 and 吃饭. The lists were made for readings that are not obvious, not for splitting.
- **The same mistake:** 明天天气, 每天天亮, 星期天天气. And 天天学习 is a real repetition, but an adverb: whether its second 天 may be neutral has to be looked up.
- **Third tones may suffer too.** Which of several thirds changes depends on where the words end. How often this goes wrong was not counted.
- **The corpus hardly shows it.** In the 2,000 working sentences the rule reaches across two words of CC-CEDICT 9 times, and most of these are real repetitions (一下下, 皱皱眉). So the score will not move, and the fix needs phrases of its own.

## Steps

- [ ] **Write the test first:** about 20 everyday phrases, with words that meet in the same character (今天天气, 明天天气, 每天天亮) and real repetitions that must stay (想想, 看看书, 皱皱眉). Every expected answer has a source.
- [ ] **Give `split` more words,** used for splitting only and not for readings: those of CC-CEDICT with two to four characters. It has 61,016 with two characters, and `split` lacks 45,165 of them, so look at the size of the file and at rare words that swallow common ones. Our `words.txt` already comes from there, under the same licence.
- [ ] **If that breaks more than it mends,** only narrow the rule for repetitions: not where one of the two characters forms a known word with its other neighbour.

## The rule

On the working sentences of the [tone experiment](../experiments/spoken-tones/README.md), the share among the accepted tones stays at 98.7% or more, and the share with more than one accepted tone at 4.1% or less. All phrases of the new test are right. The final sentences were scored once and must not guide the choice; if the rules change, they are scored again at the end, and the report says that it is the second time.

## Done when

The test passes, the numbers in `docs/tones-and-pitch.md` and in the report are those of the new rules, and `speech-coach analyze samples/weather.wav 今天天气很好` gives no reason for the second 天.
