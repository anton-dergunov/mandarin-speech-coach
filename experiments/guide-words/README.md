# The example words of the guide

**29 December 2026. Status: the owner's listening is open.**

Are the example words of the [guide](../../web/src/guide/guide.json) said well enough to learn from? Each of the 181 words was said once by Gemini Kore (`gemini-2.5-flash-tts`, the prompt of the app), and Qwen3-ASR 1.7B (8 bit) wrote down what it heard. A word counts as doubted if its pinyin differs, or its tone cannot be the written one.

## Found so far

| | Words | Doubted |
| --- | ---: | ---: |
| Single characters | 139 | 29 |
| Longer words | 42 | 3 |

- **Two recordings were plainly broken.** For 老师 the voice made up a whole sentence of 4.6 seconds. 下 was cut off after 0.25 seconds, and Qwen still heard it right: only the length gave it away.
- **Another take often helps.** The 32 doubted words and 下 were said twice more. The second take was heard as written for 19 of the 33, the third for 4 of the rest.
- **Ten stay doubted after three takes:** 一定 只 嗡 外 大 飞 插 牙 骂 麻. The recognizer may be at fault: it knows no context, and prefers common words. It wrote 马 for all three takes of 麻.
- **Our present model is no use here:** it doubted 90 of 181.

The app has the first take that was heard as written, and the first take of all for the ten.

## The listening

In Goldset, without saying which words were doubted: the ten, 12 others as a control, and the 41 pairs of the guide with the question whether the difference is heard.

## What this cannot say

- The recognizer writes characters, so a slightly wrong sound or tone can pass.
- The owner is a beginner. "Not sure" is an answer, and no answer proves that a recording is right.

## Files

- `results.json`: what was heard in each take, which take is kept, and whether it is still doubted. The recordings are not in the repository.
- `words_task.py`, `goldset_ui/`: the listening. Its first lines hold the commands.
