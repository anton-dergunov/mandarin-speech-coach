# Which tones would a speaker use?

**Status:** complete, 28 December 2026.

**Decision: the library's rules stay, now with more words to split by.** On 7,982 sentences that no rule was made from, the tone that the speaker used is among the accepted ones for **98.6%** of the syllables (95% interval 98.6 to 98.7). More than one tone is accepted for 3.9% of them. The target was 97% and at most 5%.

**These sentences were scored three times.** The rules changed twice after the first time, because of [mistakes in everyday phrases](#words-that-meet) that the score had not shown. Both changes were chosen on such phrases and the working sentences only. A last change, to [doubled adjectives](#doubled-adjectives), was not scored on them again: it touches 29 of their 129,783 syllables, so it can move no share by more than 0.02 points. Neither was [a correction for 不是](#words-that-meet), which occurs about 90 times in all sentences, nor were the [characters with several readings](#characters-with-several-readings) of 30 December, which touch 75 syllables.

**That holds for one professional speaker from the north, reading.** Other voices, southern ones above all, use fewer neutral tones.

## The rule, written before the rules were finished

It is in [`config.json`](config.json). 2,000 sentences, drawn at random, were for work. The other ones were scored at the end, and nothing changed after that until the [later rounds](#words-that-meet). A second answer is accepted for a group of syllables if the speaker uses it in at least 10% of at least 30 working cases.

A first look at the working sentences came before the rule was written, so the 10% was chosen with some knowledge of them. The final sentences were known only from the totals of the preliminary run earlier that day.

## Results

129,783 syllables of the final sentences.

| Expected tones from | First answer right | Among the accepted | More than one accepted |
| --- | ---: | ---: | ---: |
| `pypinyin` | 91.9% | 91.9% | – |
| `pypinyin` with its tone changes | 92.8% | 92.8% | – |
| `pypinyin` and "a third before a third becomes a second" | 95.2% | 95.2% | – |
| Ours, first round | 96.8% | 98.6% | 4.1% |
| Ours, second round | 97.0% | 98.6% | 3.9% |
| **Ours, third round** | **97.0%** | **98.6%** | 3.9% |

The preliminary numbers were 91.9, 92.8 and 95.2%, so they are confirmed.

| Ours, by group | Syllables | First answer right | Among the accepted | More than one accepted |
| --- | ---: | ---: | ---: | ---: |
| Neutral is accepted | 11,218 | 82.5% | 98.2% | 31.7% |
| Third before third | 6,148 | 91.6% | 94.9% | 19.2% |
| 一 | 1,943 | 95.6% | 96.5% | 0.8% |
| 不 | 1,371 | 91.6% | 98.1% | 7.4% |
| All others | 109,103 | 98.9% | 98.9% | 0.2% |

The working sentences gave nearly the same, 98.7% and 3.9%, so the rules do not just fit the sentences that they were made from.

## What the working sentences showed

| Case | Cases | The speaker said |
| --- | ---: | --- |
| A syllable that the dictionary calls neutral and `pypinyin` does not | 699 | neutral 323, **the full tone 371** |
| 个 | 136 | neutral 85, fourth 51 |
| A repeated word, as in 想想 | 81 | the full tone 55, neutral 22 |
| A doubled word of the dictionary, as 天天 or 常常 | 76 | the full tone 74, neutral 2 |
| Third before third, the last pair | 1,234 | second 1,166 |
| The third before that, in one word or between two single characters | 161 | second 139, third 22 |
| The third before that, at the border of a longer word | 118 | third 107, second 11 |
| 为 as a word of its own | 56 | second 31, fourth 25 |

- **"Neutral in this word" is a habit, not a rule.** This speaker said 欢 in 喜欢 with its full tone 11 times out of 12 in the first look. Whoever corrects that corrects a professional.
- **`pypinyin` reads some common words wrongly,** 照片 as `piān` for one. It also takes 子 in 男子 for neutral. The word list from CC-CEDICT corrects both kinds, and adds the neutral tones that `pypinyin` lacks: 4,582 words.
- **A library for splitting words does not help.** With the words of `jieba` the first answer is right equally often (97.1%), and the accepted ones a little less (98.6 against 98.7%).

### What is still wrong

427 of the 32,892 working syllables, sorted by a program:

| Kind | Syllables | Example |
| --- | ---: | --- |
| Neutral or not | 175 | 父亲 with a neutral 亲; 十 inside a number, 五十七 |
| Another reading of the character | 123 | 血 as `xiě`, 长 as `cháng` |
| Second or third | 93 | A third tone kept before a third, probably at a small pause |
| 一 and 不 | 21 | 一 as a plain number: 一加一 |
| A tone that no dictionary gives | 15 | Names, slips, or mistakes in the labels |

## Words that meet

In 今天天气很好 the library once accepted a neutral tone for the 天 of 天气, as if 天天 were a repeated verb. It split words by the lists that it has for readings, and those lack everyday words that `pypinyin` reads right without them: 今天, 天气, 学习. The corpus hardly shows this, so everyday phrases with known tones became a [test](../../tests/test_tones.py).

**The rule, set before the change:** all of these phrases right, and on the working sentences no worse than before. About 20 variants were tried there, and they differ by a few syllables only, so the phrases decided more than the score.

| Working sentences, 32,892 syllables | Not accepted | First answer right | More than one accepted |
| --- | ---: | ---: | ---: |
| Before | 443 | 96.9% | 4.1% |
| All words of CC-CEDICT with two to four characters, always the longest | 460 | 97.1% | 3.7% |
| Second round | 441 | 97.1% | 3.9% |
| Third round | 440 | 97.1% | 3.9% |
| With doubled adjectives | 439 | 97.1% | 3.9% |
| With 不是 corrected | 437 | 97.1% | 3.9% |
| **Now, with [characters of several readings](#characters-with-several-readings)** | **427** | **97.1%** | **3.8%** |

- **More words alone make it worse.** 朋友圈 as one word hides 朋友 with its neutral 友. So the new list, 65,740 words of two or three characters, only says where words end, and readings are still looked up without it.
- **A verb is repeated before its object too:** 皱皱眉 is 皱 and 皱眉. The rule for 想想 now covers it.
- **教育局局长 looks the same but is not** (third round). The second round accepted a neutral 局 there, and did so wrongly in three working cases: 局长, 车头, 队服. Now the word must have a meaning in CC-CEDICT that begins with "to", as 皱眉 has and 局长 has not. Doubled adjectives such as 规规矩矩 are exempt.
- **等等我 may be neutral like 等等** (third round). The rule for third tones had overwritten that answer.
- **天天, 常常 and 往往 keep their full tone,** as CC-CEDICT writes them: the speaker used a neutral one in 2 of 76 such cases, under the 10% for a second answer. A [description by a linguist](https://mangolanguages.com/resources/learn/grammar/mandarin-chinese/how-to-use-reduplications-in-mandarin-chinese) agrees: neutral in repeated verbs, full in doubled nouns and adverbs. 等等, 谈谈 and 抱抱 are in the dictionary too, but are verbs, so they stay out of the list.
- **不是 has a full 是.** CC-CEDICT lists it twice: `bu4 shi4`, "is not", and `bu4 shi5`, "a fault". The list preferred the neutral one. The speaker said 是 in full in all 91 cases.
- **Third tones gain most:** the first answer for a third before a third is right for 91.6% instead of 88.8%. Accepted ones lose 0.1 points there.

### Doubled adjectives

`pypinyin` does not know 漂漂亮亮 and read it as `piāo piāo`. Of 33 everyday adjectives of this form 6 were read wrongly, 仔仔细细 and 暖暖和和 among them. Now AABB is read like AB, unless a dictionary lists it as a whole.

- **Checked against CC-CEDICT,** which lists 114 such words whose AB we know: AB gives its reading for 111. The other three, such as 吱吱嘎嘎, are listed as a whole, so they stay right.
- **A neutral B gets its full tone back:** 大方 is `dà fang`, but 大大方方 ends in `fāng fāng`, as CC-CEDICT writes it. The second A may be neutral, as [described](https://mangolanguages.com/resources/learn/grammar/mandarin-chinese/how-to-use-reduplications-in-mandarin-chinese) for `piàopiao`.
- **爸爸妈妈 is not a doubled 爸妈:** where AA is a word with the same reading and a neutral second syllable, nothing changes.

### Characters with several readings

30 of the 3,267 [phrases to practise](../phrases/README.md) had a wrong reading, one each. They were found on 30 December 2026 by reading a list of all characters with several readings. The corpus had hardly shown them: it is news and blogs, and nobody plays the guitar there.

| Cause | Examples | Correction |
| --- | --- | --- |
| Two words read as one | 说中文 with 说中 `zhòng`, 没收到 with 没收 `mò`, 做作业 with 做作 | These words end before certain characters |
| A rare word of CC-CEDICT | 都会 as "metropolis" `dū`, 过得, 照得, 那是 | The list says what they mean today |
| A character as a word of its own | 弹, 切, 教, 佛, 尽, 拽 | The reading of CC-CEDICT with the fitting meaning |
| The same, where its neighbours decide | 量一下, 待一会儿, 睡不着, 睡好觉, 多长时间, 得找人 | Small rules |

- **No general rule was better.** Cutting words from the right where both ways are equal, reading only inside our own words, and the words of `jieba` each corrected some phrases and broke others, 睡觉, 有空位 and 还钱 among them. On the working sentences they made between 6 syllables fewer and 7 more wrong.
- **得 and 吧 as particles no longer accept a full tone:** `dé` and `bā` are other words.
- **哦 accepts two tones,** because CC-CEDICT has `ó` for surprise and `ò` for "I see".
- **衣服还没干 is a makeshift.** 干 is "dry" only after a thing that can dry, from a short list.
- **There are surely more.** [Plan 19](../../plans/19-check-the-texts.md) looks for them systematically.

## Exceptions to the 10% rule

Four second answers rest on too few cases for it:

- **看一看, 好不好** (4 and 10 cases): neutral comes from the textbooks, although this speaker mostly used the changed tone.
- **等等我** (3 cases, all with the changed tone): a repeated verb may be neutral, whatever follows.
- **小姐** (10 cases): if 姐 may be neutral or third, then 小 may be third or second.

## Limitations

- One speaker. The labels are the work of listeners, and were not checked against the sound here.
- A noun that also has a verbal meaning still passes for a repeated verb if its first character stands alone before it, as in 风光. In all 10,000 sentences that is 2 of 46 cases, too few for another rule.
- 和 in 暖暖和和 is only accepted as neutral, because no source here gives its full tone.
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
$R dictionary   # makes words.txt, split.txt and verbs.txt in src/mandarin_speech_coach/data
$R work         # also prints the errors
$R final        # refuses to run twice: remove "final" from results.json first
```
