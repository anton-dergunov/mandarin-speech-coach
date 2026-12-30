# Tones and pitch

Why a correct phrase does not look like the textbook, and how pitch should be measured and shown.

## Dictionary tones and spoken tones

| Tone | Dictionary | In a phrase |
| --- | --- | --- |
| 1 | high and level (55) | the same |
| 2 | rising (35) | often dips a little before it rises |
| 3 | falling, then rising (214) | mostly just low (21), the "half third". The full shape appears alone or at the end, but even there [often not](#the-shape-to-expect) |
| 4 | falling (51) | the same; before another fourth tone it falls less far |
| neutral | – | short, at a height that the tone before it decides |

And some tones change:

- **Third before third:** the first becomes a second tone. 你好 `nǐ hǎo` is said `ní hǎo`. In a longer chain it depends on how the words group: 展览馆 is 2-2-3, but
  我很好 may be 2-2-3 or 3-2-3.
- **不** is `bú` before a fourth tone. **一** is `yí` before a fourth, `yì` before the others, and `yī` when counting or alone.
- **Neutral syllables** in words such as 谢谢, 妈妈, 东西 and, in many dictionaries, 喜欢.

## The example that started this

The prototype was given 我喜欢机器学习 from a speech synthesizer, and the plot looked wrong: 我 rises, although it has the third tone.

![The prototype's plot](assets/prototype-plot.png)

| Syllable | Dictionary | What the plot shows | Explanation |
| --- | --- | --- | --- |
| 我 | 3 | rises, about 245 to 285 Hz | third before third: said as a second tone |
| 喜 | 3 | falls, about 250 to 200 Hz | half third |
| 欢 | 1 | flat, near 215 Hz, far below 机 at 320 Hz | probably neutral: 喜欢 is `xǐhuan` in many dictionaries |
| 器 | 4 | falls steeply | as expected |
| 学, 习 | 2 | dip, then rise | as expected |

The speech and the measurement were right, and the expectation was wrong. A tool that compares with dictionary tones teaches mistakes.

## How to know which tones are expected

The library works them out from the text, without a model, in `tones.py`. Each syllable gets its accepted tones, the usual one first, and the reason if they are not simply the dictionary's.

1. **Read** each character with `pypinyin`, corrected by a list of 4,585 words from CC-CEDICT: 照片 is `zhàopiàn`, 子 is neutral in 桌子 but not in 男子. A doubled adjective is read like the simple one: 漂漂亮亮 like 漂亮. For a character that is a word of its own, small rules look at its neighbours: 弹 is `tán`, and 着 is `zháo` in 睡不着.
2. **Split** into words, always the longest known one. A second list, 65,738 words from CC-CEDICT such as 今天 and 天气, serves only this step. Nothing reaches across punctuation.
3. **Apply the rules:**

| Rule | Accepted | From |
| --- | --- | --- |
| Neutral in this word: 喜欢, 谢谢, 东西 | neutral, or the full tone | CC-CEDICT; the full tone from CSMSC |
| 一 before a fourth tone, before others | 2, 4 | [Textbook](https://www.polyu.edu.hk/bepth/introduction-to-phonetics/tones/tone-sandhi/) |
| 一 in numbers and orders: 第一, 十一, 一号 | 1 | [Textbook](https://studycli.org/learn-chinese/tone-changes-in-mandarin/) |
| 不 before a fourth tone | 2 | [Textbook](https://www.polyu.edu.hk/bepth/introduction-to-phonetics/tones/tone-sandhi/) |
| 一 and 不 between equal words: 看一看, 好不好 | neutral, or as above | [Wikipedia](https://en.wikipedia.org/wiki/Standard_Chinese_phonology), after Duanmu |
| Third before third, the last pair | 2 | [Textbook](https://www.polyu.edu.hk/bepth/introduction-to-phonetics/tones/tone-sandhi/) |
| The thirds before that | 2 or 3 | They [depend on words, stress and dialect](https://en.wikipedia.org/wiki/Standard_Chinese_phonology); the order from CSMSC |
| A repeated verb, also before its object: 想想, 皱皱眉, 等等我. The second syllable of a doubled adjective: 漂漂亮亮. Not 天天, 常常 or 教育局局长 | the tone it would have anyway, or neutral | [A linguist's description](https://mangolanguages.com/resources/learn/grammar/mandarin-chinese/how-to-use-reduplications-in-mandarin-chinese); the full tone from CSMSC |
| 个; 为 alone | two answers | CSMSC |

**[Measured](../experiments/spoken-tones/README.md)** on 28 December 2026 against the labels of CSMSC, which give tones as spoken: 7,982 sentences, 129,783 syllables, one professional speaker.

| Expected tones from | First answer right | Among the accepted |
| --- | ---: | ---: |
| `pypinyin` | 91.9% | 91.9% |
| `pypinyin` with its tone changes | 92.8% | 92.8% |
| **Ours** | 97.0% | **98.6%** |

More than one tone is accepted for 3.9% of the syllables.

- **Words with a "neutral" syllable are often said in full:** by this speaker in 379 of 707 cases. So the full tone is never a mistake there.
- **A full tone for 子 in 桌子** is not accepted yet, though southern speakers use it. [Plan 10](../plans/10-verdict-and-guidance.md) decides how to treat it.
- **The half third is a shape, not another tone.** Such a syllable keeps the 3. It is low wherever it is not the last before a pause, and often there too.
- **皱眉 is a verb and 局长 is not,** as far as CC-CEDICT gives a meaning with "to" (18,470 words). Only so does 皱皱眉 differ from 教育局局长.
- **When the text is not enough,** state the tones by hand, and they win: `--tones 11` makes 东西 mean east and west.

## Measuring pitch

`pitch.py` does it in six steps. [Measured](../experiments/pitch/README.md) on 28 December 2026.

| Step | How | Why |
| --- | --- | --- |
| **Extract** | SwiftF0, a small neural network | Better than Praat on both of our tests, with far fewer leaps, and an MIT licence. 8 ms for a short phrase |
| **Clean** | Drop unsure frames, and those outside the speaker's range: from 0.55 × the first quartile to 1.5 × the third. Then a median over 3 frames of 16 ms | The usual limit of 0.75 cuts off real third tones |
| **Cut** | Only the final. It begins with the voice after a voiceless initial, and after the usual length of a voiced one | Consonants bend the pitch. 99.4% of these starts are within 50 ms of the hand-checked ones |
| **Leaps** | Where the pitch jumps by 9 semitones or more from one frame to the next, only the longest piece stays | No voice does that. The extractor took a creaky edge for a voice an octave away. [2% of learners' syllables](../experiments/test-sets/README.md#syllables-without-a-pitch-curve) had such a leap |
| **Scale** | Semitones around the speaker's median | Comparable between voices |
| **Stretch** | 20 points. Gaps under 50 ms are bridged, longer ones stay | Slow and fast syllables become comparable |

**No curve is an answer too,** and comes with its reason: the syllable was not found (shorter than 60 ms), a neighbour was not found, no voice, or too little voice. Creaky third tones are the usual case. A missing curve is no sign of a mistake.

**The learner's voice.** The median of one phrase is off by 0.6 semitones in the middle, but for one short phrase in ten by 2.5. So `analyze` accepts a `voice`, measured on earlier recordings with `measure_voice`, and the result says whether it had one.

### The shape to expect

The curve that a tone usually has **between its two neighbours**, averaged over 40 native speakers of AISHELL-3. It is measured, not drawn by hand, so the low third tone inside a phrase and the height of a neutral one come out by themselves. Where several tones are accepted, the closest one counts: 欢 in 喜欢 may be neutral or have its first tone.

**The third tone before a break only falls** in these averages. Only 8% of such syllables rise by more than a semitone at the end. The full shape from the textbook is just as right, so a rise there must never count as a mistake.

**The distance** between two curves has two parts: how much higher one is, and how different their shapes are. It describes; it does not judge. The nearest expected shape names the right tone for only 62% of the syllables of a professional speaker, and that is the number that the [tone classifier](../plans/08-tone-classifier.md) has to beat.

![我喜欢机器学习, as the library draws it](assets/pitch-per-syllable.png)

This is `speech-coach analyze samples/machine-learning.wav 我喜欢机器学习 --plot picture.png`, another synthetic voice than in the first picture: 我 rises, 喜 only falls, 器 falls steeply, 学 and 习 dip and rise. This voice says 欢 with its full first tone.

## Showing it

1. **What was expected:** each character with its syllable, with the contour, number and colour of the tone as spoken, and a small mark where it differs from the dictionary: contour → contour, `3→2` in the command.
2. **The shape to aim for:** first the average of native speakers, later the curve of a reference voice, stretched to the same syllable so that speed does not matter.
3. **The verdict,** and the sound to practise.

[Acervo](https://github.com/anton-dergunov/acervo-llm-dictionary/blob/main/docs/features/articles.md) draws a syllable and a small tone contour over each character, in colours that Pleco and MDBG made familiar: 1 red, 2 orange, 3 green, 4 blue,
neutral grey. This project uses the same look with the number beside the contour, except that Acervo shows dictionary tones on purpose. The contours are signs with the textbook shape, so the third tone dips; the band under the curve shows what speakers really do.

## Does seeing pitch help?

Studies say yes, for learners of Mandarin. They were collected in July 2026 and have not been read again for this document:
[tone feedback with Praat](https://www.researchgate.net/publication/358658691_Computer-aided_feedback_on_the_pronunciation_of_Mandarin_Chinese_tones_using_Praat_to_promote_multimedia_foreign_language_learning),
[self-directed training against listen-and-repeat (2025)](https://www.researchgate.net/publication/396240483_Enhancing_Mandarin_tone_acquisition_Computer-assisted_pronunciation_training_in_self-directed_L2_learning),
[a trial of multimodal tone training (2025)](https://www.tandfonline.com/doi/full/10.1080/09588221.2025.2571696), and
[visualizations made by learners](https://www.researchgate.net/publication/277655376_Acquisition_of_L2_Mandarin_Chinese_tones_with_learner-created_tone_visualizations).
