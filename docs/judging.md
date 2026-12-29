# How a tone is judged, in simple terms

You read a sentence aloud. The app knows which tones it should have, from the text and our [tone rules](tones-and-pitch.md#how-to-know-which-tones-are-expected). The question is only: **did you say them?** This page explains the ways to answer it, and how we know which way is better. The full numbers are in [the report](../experiments/test-sets/README.md).

## Three ways to answer

| | How it works |
| --- | --- |
| **Read what was recognized** | A speech model writes the characters it heard. We turn them into pinyin and compare with the target. The practice page does this today, and says "heard", never "wrong" |
| **Ask how sure the model is** | The same model, but we take its probabilities instead of its text: how likely is *any* character with the expected tone at this moment? If that is unlikely, the tone was probably wrong. So far only in the experiment |
| **Compare the pitch** | No speech model judges here. We measure the pitch of the syllable and compare it with the average curve of native speakers for each tone. If another tone is nearer than the expected one, it is suspicious. The practice page draws these curves, but does not judge by them |

## Why not simply use speech recognition?

It is the obvious idea: recognize the syllables, read off their tones. There are three problems.

- **The recognizer's mistakes look like yours.** If it mishears a correct syllable, you get the blame. That happens to 15% of learners' correct tones, and to over 20% of native speakers' at normal speed.
- **It only says yes or no.** "Surely wrong" and "a little unclear" look the same. Probabilities let us choose how strict to be.
- **Characters can hide the tone.** A recognizer prefers characters that make sense together, so it may repair a mistake. And 长 is written the same whether you said `cháng` or `zhǎng`.

A stronger recognizer, such as Whisper, may be worse for this, because it leans even more on what makes sense. We have not measured that.

A better fit is a recognizer that writes **pinyin with tones** and no characters. A ready one exists, `snu-nia-12`, but it has no licence. [Plan 09](../plans/09-pinyin-model.md) trains our own.

## How we know which way is better

Two kinds of recordings, two questions:

| Recordings | What we know | What they show |
| --- | --- | --- |
| **Learners** ([OMPAL](models-and-data.md#speech-of-learners)) | Three teachers marked every consonant, vowel and tone as right or wrong. They did not note which tone was said instead | How many mistakes are found, and how many correct tones are blamed |
| **Native speakers** | Only the text. We assume that they speak correctly | How often correct speech is blamed |

**Teachers disagree too,** so 100% is not the goal. We take the tones on which two teachers agree, and ask what the third one says:

- of the tones that both call **wrong**, the third calls 57% wrong as well;
- of the tones that both call **right**, the third calls 4.9% wrong.

Then each method takes the place of the third teacher, and may blame as many correct tones, 4.9%:

| | Wrong tones found |
| --- | ---: |
| **One teacher** | **57%** |
| `snu-nia-12`, writes pinyin with tones | 45% |
| How sure our present model is | 42% |
| Compare the pitch | 30% |

"Read what was recognized" is not in this table: it cannot be made stricter, and it blames about three times as many correct tones.

The lead of `snu-nia-12` over our present model is small, and may be chance on these 23 learners.
