# Slow recordings, or stretched ones?

**30 December 2026. Status: complete. By the rule no slow direction wins, but the owner decided to record all phrases slowly, with `gentle`, in two voices of the newer Gemini 3.8.**

The page plays every recording at 0.75× by stretching it, which sounds a little artificial to the owner. Gemini can also be asked to speak slowly. Is that better to learn from? If yes, the phrases of the collection are recorded slowly too. If no, nothing is.

**The slow recordings are liked, but not by enough for the rule.** They got the better marks for phrases of three and more syllables, and the only two faults, both in 水果. The owner says that the slow voice was really good.

**Gemini cannot be told how slow.** One direction hardly changes the pace, the next one doubles it and puts pauses between the words. None comes near the 1.33 of a recording at 0.75×.

## What the pilot shows

Ten phrases, both voices, five directions, one take each: 100 recordings for $0.15. The words of each direction are in [`config.json`](config.json).

| Direction | Kore: times as slow | silent gaps | doubted | Charon: times as slow | silent gaps | doubted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| The clear recording | 1.00 | 2 | 0 | 1.00 | 1 | 0 |
| The same at 0.75× | 1.33 | – | – | 1.33 | – | – |
| `unhurried` | 1.13 | 2 | 1 | 1.18 | 1 | 0 |
| `gentle` | 2.03 | 15 | 2 | **1.61** | **5** | **1** |
| `teacher` | **1.97** | **13** | **1** | **1.78** | **7** | **0** |
| `connected` | 2.63 | 17 | 4 | 2.54 | 18 | 0 |
| `melody` | 3.01 | 23 | 0 | 3.31 | 13 | 0 |

Bold is what the owner listens to. The pace is the median over the ten phrases. A gap is 0.2 seconds of silence inside a phrase. "Doubted" is by Qwen3-ASR.

- **Kore falls into single words sooner than Charon,** and says a short word twice: 水果 in two directions, and 鱼, 很好 and 对不起 in one each.
- **"Without pauses between the words" did not help.** The direction that asks for it has the most gaps in Charon's voice.
- **The voices become lower:** by 0.5 to 1.7 semitones for Kore and 1.2 to 2.4 for Charon, by their medians. So slow recordings would need a pitch range of their own for the curves.

## The listening

24 screens in Goldset, 4 of them repeated. Each has one phrase in one voice: the clear recording, stretched by the browser as our page does it, beside the one or two slow ones, in random order and without names. All are equally loud and packed in the same way. The owner gives each a mark from 1 to 5, and says if something is wrong or if it falls into single words.

**The rule was written before any recording:** a direction wins if its average mark beats that of the stretched recording by more than the owner's own marks differ on repeated screens, and if it is not called wrong or broken into words more often.

**Changed after the measuring, before any listening:** `gentle` and `unhurried` were added, because the first three directions were far too slow. A direction over 2 times as slow is out, because that is the slowest speed that the page offers.

### What the owner heard

All 24 screens are answered ([`labels.json`](labels.json)). Average marks of the first showings:

| | Stretched to 0.75× | `gentle` | `teacher` |
| --- | ---: | ---: | ---: |
| Kore | 4.4 | – | 4.4 |
| Charon | 4.1 | **4.6** | 4.2 |
| Kore, 4 phrases of one or two syllables | 4.75 | – | 3.5 |
| Kore, 6 longer ones | 4.2 | – | **5.0** |
| Charon, 4 phrases of one or two syllables | 4.75 | 5.0 | 3.5 |
| Charon, 6 longer ones | 3.7 | 4.3 | **4.7** |

- **By the rule nothing wins.** The best lead, 0.5 for `gentle` by Charon, is smaller than the 0.8 by which the marks differ on repeated screens. More than half of that difference comes from one screen, 鱼 by Kore.
- **`gentle` by Charon** was marked better than the stretched recording for 5 phrases, equal for 4 and worse for 1, and never as wrong.
- **`teacher` is good for phrases and risky for words:** Kore says 水果 twice, which Qwen had noticed, and Charon says it like "shuee", which Qwen had not.
- **Nothing falls into single words** to the owner's ear, although the program counted 5 to 13 silent gaps.
- **The split by length was made after seeing the answers,** with four and six phrases in a group. It is a hint, not a result.

### The decision

**`gentle` for Charon and Kore,** decided by the owner on 30 December 2026, after also hearing Kore's ten `gentle` recordings, this time not blind. The rules above had excluded them, for a pace of 2.03 and two doubts.

- `teacher` by Kore has many stops, as if she were teaching. `gentle` is better.
- 鱼 and 水果 are said twice. That is a small fault to the owner.
- The last syllable of 你叫什么名字？ sounds wrong. Qwen had heard the phrase as written.

**Kore did not stay.** In a trial of 30 phrases she said short words twice and made up a sentence, more than the owner wanted.

## A newer model

**Vindemiatrix and Charon of Gemini 3.8 say all phrases, slowly and at the normal pace.** 30 December 2026. The rules are in [`women.json`](women.json), written before recording and before listening.

Eight voices said the same 30 phrases with `gentle`, and six of them also with the direction of the clear recordings. First takes that Qwen doubted, of 30:

| | Slow | Clear | Said twice |
| --- | ---: | ---: | ---: |
| *Kore of 2.5, the trial before* | *6* | – | *3* |
| Kore of 3.1 | 0 | – | 0 |
| **Charon of 3.8** | 0 | 0 | 0 |
| **Vindemiatrix** | 1 | 1 | 0 |
| Leda | 1 | 0 | 0 |
| Kore of 3.8 | 1 | 2 | 0 |
| `zh-cn-techagent-1`, the only Mandarin woman in Google's library | 1 | 1 | 0 |
| Erinome | 3 | 1 | 0 |
| Sulafat, out: never right with 词 | 3 | – | 0 |

**The fault was the model's, not the speaker's:** Kore of a newer model repeats nothing. Kore of 3.1 was not listened to, because Google retires that model in February 2027.

The owner's average marks, 23 blind screens, nothing marked as wrong ([`women-labels.json`](women-labels.json)):

| | Slow | Clear | Both |
| --- | ---: | ---: | ---: |
| **Vindemiatrix** | 4.71 | 4.60 | **4.67** |
| Erinome | 4.29 | 4.80 | 4.50 |
| Kore of 3.8 | 4.71 | 4.00 | 4.42 |
| Leda | 4.86 | 3.60 | 4.33 |
| `zh-cn-techagent-1` | 4.71 | 3.60 | 4.25 |
| *Kore of 2.5, as in the app* | – | *4.40* | – |
| **Charon of 3.8** | **5.00** | 4.25 | |
| *Charon of 3.1, as in the app* | *4.00* | ***4.75*** | |

- **The woman:** Vindemiatrix leads Erinome by 0.17, less than the 0.21 by which the marks differ on repeated screens. So the owner chose, after hearing both once more by name: Vindemiatrix is clearer where it matters, with a lower and fuller voice.
- **Charon, clear:** by the rule the present recordings stay, and they stay the default. The new ones are made as well, so that he sounds the same at both paces and has a model that goes on.
- **Few phrases:** 7 slow and 5 clear ones for the women, 4 and 4 for Charon.
- **Some sounds are cut off at the top:** Google delivers them too loud. It is short, at most half a millisecond. Recordings with three or more samples in a row at the limit: Erinome 3%, Vindemiatrix 7 to 10%, Charon 27 to 47%, Kore of 2.5 in the app 40%. The owner did not mark them lower.

## What this cannot say

- One take of each: Gemini speaks a phrase differently each time.
- What is slower may be marked higher or lower for its pace alone, because no direction gives the pace of the stretched recording.
- The owner is a beginner, so the marks say what is pleasant to repeat, not what is right.

## Reproduce

The commands are in the first lines of [`slow_task.py`](slow_task.py), and of [`women.py`](women.py) for the newer model. `results.json` holds every take with its length, gaps and what was heard. The recordings stay in the ignored `data/slow-speech/`.
