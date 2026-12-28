# Which tones would a speaker use?

**Status:** complete, 28 December 2026.

**Decision: the library's rules stay.** On 7,982 sentences that no rule was made from, the tone that the speaker used is among the accepted ones for **98.6%** of the syllables (95% interval 98.6 to 98.7). More than one tone is accepted for 4.1% of them. The target was 97% and at most 5%.

**That holds for one professional speaker from the north, reading.** Other voices, southern ones above all, use fewer neutral tones.

## The rule, written before the rules were finished

It is in [`config.json`](config.json). 2,000 sentences, drawn at random, were for work. The other ones were scored once, at the end, and nothing changed after that. A second answer is accepted for a group of syllables if the speaker uses it in at least 10% of at least 30 working cases.

A first look at the working sentences came before the rule was written, so the 10% was chosen with some knowledge of them. The final sentences were known only from the totals of the preliminary run earlier that day.

## Results

129,783 syllables of the final sentences.

| Expected tones from | First answer right | Among the accepted | More than one accepted |
| --- | ---: | ---: | ---: |
| `pypinyin` | 91.9% | 91.9% | – |
| `pypinyin` with its tone changes | 92.8% | 92.8% | – |
| `pypinyin` and "a third before a third becomes a second" | 95.2% | 95.2% | – |
| **Ours** | **96.8%** | **98.6%** | 4.1% |

The preliminary numbers were 91.9, 92.8 and 95.2%, so they are confirmed.

| Ours, by group | Syllables | First answer right | Among the accepted | More than one accepted |
| --- | ---: | ---: | ---: | ---: |
| Neutral is accepted | 11,510 | 82.7% | 98.1% | 33.0% |
| Third before third | 6,174 | 88.8% | 95.0% | 19.0% |
| 一 | 1,943 | 95.6% | 96.5% | 0.8% |
| 不 | 1,371 | 91.6% | 98.1% | 7.4% |
| All others | 108,785 | 98.9% | 99.0% | 0.2% |

The working sentences gave nearly the same, 98.7% and 4.1%, so the rules do not just fit the sentences that they were made from.

## What the working sentences showed

| Case | Cases | The speaker said |
| --- | ---: | --- |
| A syllable that the dictionary calls neutral and `pypinyin` does not | 709 | neutral 323, **the full tone 379** |
| 个 | 137 | neutral 85, fourth 52 |
| A repeated word, as in 想想 | 137 | the full tone 112, neutral 22 |
| Third before third, the last pair | 1,238 | second 1,171 |
| The third before that, in one word or between two single characters | 223 | second 141, third 82 |
| The third before that, at the border of a longer word | 54 | third 47, second 7 |
| 为 as a word of its own | 54 | second 30, fourth 24 |

- **"Neutral in this word" is a habit, not a rule.** This speaker said 欢 in 喜欢 with its full tone 11 times out of 12 in the first look. Whoever corrects that corrects a professional.
- **`pypinyin` reads some common words wrongly,** 照片 as `piān` for one. It also takes 子 in 男子 for neutral. The word list from CC-CEDICT corrects both kinds, and adds the neutral tones that `pypinyin` lacks: 4,581 words.
- **A library for splitting words does not help.** With `jieba` the first answer is right a little more often (97.1 against 96.9%), and the accepted ones a little less (98.5 against 98.7%).

### What is still wrong

443 of the 32,892 working syllables, sorted by a program:

| Kind | Syllables | Example |
| --- | ---: | --- |
| Neutral or not | 180 | 父亲 with a neutral 亲; 十 inside a number, 五十七 |
| Another reading of the character | 133 | 血 as `xiě`, 长 as `cháng` |
| Second or third | 94 | A third tone kept before a third, probably at a small pause |
| 一 and 不 | 22 | 一 as a plain number: 一加一 |
| A tone that no dictionary gives | 14 | Names, slips, or mistakes in the labels |

## Exceptions to the 10% rule

Three second answers rest on too few cases for it:

- **看一看, 好不好** (4 and 10 cases): neutral comes from the textbooks, although this speaker mostly used the changed tone.
- **小姐** (10 cases): if 姐 may be neutral or third, then 小 may be third or second.

## Limitations

- One speaker. The labels are the work of listeners, and were not checked against the sound here.
- The text does not show where a speaker pauses, and a pause can stop the change of a third tone.
- The half third is not in the labels, so nothing here tests it.
- The licence of CSMSC was not found in writing. Its texts and labels stay local; here are only counts and single words.

## Method

- **Data.** The labels of CSMSC for 10,000 sentences. In two, characters and labels do not pair. Numbers 1 to 20 are left out of the final ones, because they were read to learn the format.
- **儿** that is one syllable with the character before it is not scored, but the rest of the sentence is.
- **Groups** depend on the text alone, not on what was said. The interval draws whole sentences.
- **Versions.** CC-CEDICT of 2 September 2026, `pypinyin` 0.56.0, `jieba` 0.42.1.

## Reproduce

Needs the labels, which the [alignment experiment](../alignment/README.md) downloads. Each stage takes seconds.

```bash
uv run --group experiments python experiments/alignment/run.py corpus
R="uv run --group experiments python experiments/spoken-tones/spoken_tones.py"
$R dictionary   # makes src/mandarin_speech_coach/data/words.txt
$R work         # also prints the errors
$R final        # refuses to run twice: remove "final" from results.json first
```
