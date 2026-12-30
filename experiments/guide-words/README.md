# The example words of the guide

**30 December 2026. Status: complete.**

**Gemini Kore, the best voice for phrases, is not good enough for every single word.** The guide named another voice, or a recording of a person, for 8 words and 10 pairs.

**Since later that day Gemini 3.1 Charon is the default,** and Kore the second voice. So the guide now names Kore for the six words and three pairs in which Charon failed the check, and no longer offers Kore where the owner rejected her. Most pairs were approved in Kore's voice. In Charon's, only the recognizer has heard their words.

Are the example words of the [guide](../../web/src/guide/guide.json) said well enough to learn from? Each of the 181 words was said once by Gemini Kore (`gemini-2.5-flash-tts`, the prompt of the app), and Qwen3-ASR 1.7B (8 bit) wrote down what it heard. A word counts as doubted if its pinyin differs, or its tone cannot be the written one.

## What the recognizer heard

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

### What the owner heard

| | Asked | Kore is good | Kore is not |
| --- | ---: | ---: | ---: |
| Words that the recognizer doubted | 10 | 6 | 4: 只 大 一定 飞 |
| Words that it did not | 12 | 9 | 3: 七 看 奶奶 |
| Pairs: is the difference heard? | 41 | 36 | 5: j/zh, üan/ian, in/ing, ian/iang, ou/uo |

- **The notes name what to use instead.** For words Gemini 3.1 (5), a person (3, for 骂 only as the better one). For pairs Gemini 3.1 (4), WaveNet (4) and Chirp (2), five of them where Kore was good enough.
- "Use gemini" for 一定 and 奶奶 is read as Gemini 3.1, because the framed voice was the rejected one.
- 七 and 飞 are said by a person in the guide. On the practice page, which needs a voice for its curves, Gemini 3.1 says them. That was not asked.
- **The recognizer and the ear find different things.** Of the ten doubted words six are good. Of the five bad pairs it had heard both words right in four.

## Which voice can say one syllable

The same recognizer on the recordings to compare with. "As written" means the same pinyin and a possible tone.

| Voice | Single words as written | Phrases as written |
| --- | ---: | ---: |
| Gemini 3.1 Charon | 76 of 83 | – |
| WaveNet C | 73 of 83 | – |
| Chirp 3 Charon | 66 of 83 | – |
| Gemini Kore, first take | 63 of 83 | 21 of 22 |
| Kokoro 52 | 20 of 83 | 22 of 22 |

**Kokoro cannot say a single syllable well.** Often the recognizer hears a "wo" or "ni" before it. Two other Kokoro voices, tried on 15 words, are little better. In the app it speaks when Google does not, so a single word from it can mislead.

## The second voice

The guide offers every word in a second voice, to compare: Gemini 3.1 Charon. All 181 words were recorded and checked in the same way.

| Heard as written in the first take | Kore | Charon |
| --- | ---: | ---: |
| Single characters | 110 of 139 | 128 of 139 |
| Longer words | 39 of 42 | 42 of 42 |

- Of eleven doubted words nine were said twice more, and five of them were then right. 麻 and 卖 kept their first take, because the owner had approved it in the pairs.
- **Six stay doubted:** 插 麻 卖 饿 外 玩. For 玩 the recognizer heard 玩儿, with an r at the end. 插 麻 外 are doubted in Kore's voice too, so there the recognizer may be at fault. The owner approved all three in Kore's voice.
- **A second voice that failed is not offered:** Charon for these six and for three pairs with them, ch/c, tone 2/3 and ei/ai, and Kore for the words and pairs in which the owner rejected her.
- None of Charon's recordings is cut off or falls into parts.
- Apart from the words and pairs of the listening, nobody has listened to Charon's recordings: the check is the recognizer's alone.
- The owner says that Charon is sometimes wrong too. So the second voice is there to compare with, and is not the default.

## What this cannot say

- The recognizer writes characters, so a slightly wrong sound or tone can pass.
- The owner is a beginner, and judged by comparing. No answer proves that a recording is right.
- The names of the voices were shown, so a liking for one of them may play a part.
- Of the 139 single characters the owner judged 16 alone and 61 in pairs only. 62 only the recognizer has heard.

## Files

- `results.json`: what was heard in each take, which take is kept, and whether it is still doubted. The recordings are not in the repository.
- `results-second.json`: the same for the second voice.
- `labels.json`: the owner's answers.
- `phrases.json`: the words in a phrase.
- `words_task.py`, `goldset_ui/`: the listening. Its first lines hold the commands.
