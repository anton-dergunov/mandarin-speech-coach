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

After ten answers the owner, a beginner, said that a word alone cannot be judged. So there is now something to compare with, and the question is whether it is **the same word** as in the others:

- the same word by three more models: Gemini 3.1 (Charon), WaveNet C and Chirp 3 (Charon), and by a person where the guide has one;
- a short phrase with the word, from `phrases.json`, in Gemini's voice and Kokoro's, with its pinyin and meaning. The word has the same tone there as alone.

A "Not sure" from before that is asked again.

## Which voice can say one syllable

The same recognizer on the recordings to compare with. "As written" means the same pinyin and a possible tone.

| Voice | Single words as written | Phrases as written |
| --- | ---: | ---: |
| Gemini 3.1 Charon | 76 of 83 | – |
| WaveNet C | 73 of 83 | – |
| Chirp 3 Charon | 66 of 83 | – |
| Kokoro 52 | 20 of 83 | 22 of 22 |
| Gemini Kore | – | 21 of 22 |

**Kokoro cannot say a single syllable well.** Often the recognizer hears a "wo" or "ni" before it. Two other Kokoro voices, tried on 15 words, are little better. In the app it speaks when Google does not, so a single word from it can mislead.

## What this cannot say

- The recognizer writes characters, so a slightly wrong sound or tone can pass.
- The owner is a beginner. "Not sure" is an answer, and no answer proves that a recording is right.

## Files

- `results.json`: what was heard in each take, which take is kept, and whether it is still doubted. The recordings are not in the repository.
- `phrases.json`: the words in a phrase.
- `words_task.py`, `goldset_ui/`: the listening. Its first lines hold the commands.
