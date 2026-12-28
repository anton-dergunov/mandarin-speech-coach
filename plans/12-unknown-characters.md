# Plan 12: Characters that the baseline does not know

**Status:** Optional. **Depends on:** nothing open; step 2 is better after [07](07-test-sets.md). **Needs the owner:** no.

**Do this only if refused phrases get in the way before the [pinyin model](09-pinyin-model.md) is there.** That model replaces the baseline and ends the problem. If Plan 09 comes first, delete this plan.

## Why

The library refuses a phrase with a character that the baseline lacks, and 啤, 饺, 碗, 喂 and 咳 are among them. 27% of the CSMSC sentences have one ([numbers](../docs/models-and-data.md#characters-that-the-baseline-does-not-know)).

## What is known

Looked up on 28 December 2026.

- **The likely cause is an accident.** The [training script](https://github.com/jonatasgrosman/wav2vec2-sprint/blob/main/run_common_voice.py) collects its characters from only 10,000 training sentences unless told otherwise, and the model had more than 100,000. Its settings for Chinese are not published. The first version, older than that limit, lacked many of the same characters, so its texts were probably narrow too.
- **There is no newer version.** The author's last weights are of May 2021.
- **Such characters were probably trained as `<unk>`,** so the model may still know where they are.

| | Baseline | [`wbbbbb`](https://huggingface.co/wbbbbb/wav2vec2-large-chinese-zh-cn) |
| --- | ---: | ---: |
| Chinese characters | 3,441 | 5,166 |
| CSMSC sentences with an unknown one | 27% | 5% |
| Character errors on Common Voice, as each author says | 19.0% | 12.3% |
| Licence | Apache 2.0 | Apache 2.0 |

`wbbbbb` starts from the same base model, names the same training data and has the same size. Revision looked at: `b654b5f3`.

## Two ways

- [ ] **1. Align unknown characters as `<unk>`,** with the present model. Small, and it only says *where* a character is, not whether it was said well: the verdict for it must be "unsure", and it must not count as a mistake in the comparison.
  *Preliminary, script not kept:* on the 98 choosing sentences that the library refuses, 93% of the 286 borders of unknown characters were within 50 ms, and 97% of the others. The model wrote `<unk>` for at most 19 of the 143.
- [ ] **2. Try `wbbbbb` as the baseline.** It may cure both placing and hearing, so try it first if Plan 07 is done.
  - Borders: `experiments/alignment`, with settings chosen anew on the choosing sentences.
  - **Is it as literal?** A better recognizer may also repair learners' mistakes more often, which is the wrong direction for us. Compare both on OMPAL with the measures of Plan 07.

## The rule

- `<unk>`: at least 90% of the borders of unknown characters are within 50 ms on the *reporting* sentences, and the other borders in those sentences are too.
- `wbbbbb` replaces the baseline if at least 90% of its borders are within 50 ms, and it finds no fewer mistakes than the baseline at the same false alarms on OMPAL's development half.

## Tests

A phrase with an unknown character gets times for all its syllables, and no verdict for that one.

## Done when

A phrase with 啤酒 is analysed, or the report says why not.
