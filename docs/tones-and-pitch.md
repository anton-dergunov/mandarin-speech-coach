# Tones and pitch

Why a correct phrase does not look like the textbook, and how pitch should be measured and shown.

## Dictionary tones and spoken tones

| Tone | Dictionary | In a phrase |
| --- | --- | --- |
| 1 | high and level (55) | the same |
| 2 | rising (35) | often dips a little before it rises |
| 3 | falling, then rising (214) | mostly just low (21), the "half third". The full shape appears alone or at the end |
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

`pypinyin` alone is not enough. It has an option for tone changes, but it leaves 我喜欢 and 展览馆 as third tones throughout, and gives 谢谢, 妈妈, 东西 and 喜欢 without a neutral tone.

The Mandarin corpus CSMSC labels tones as they were spoken, so rules can be tested without a linguist. A first quick run on 9,776 sentences (159,098 syllables; one professional speaker), 28 December 2026:

| Rule | Tones equal to the label |
| --- | ---: |
| `pypinyin` | 91.9% |
| `pypinyin` with its tone changes | 92.8% |
| `pypinyin` and "a third before a third becomes a second" | 95.2% |

`pypinyin` found 76% of the neutral tones. **Preliminary:** the script was not kept; [Plan 03](../plans/03-tones-as-spoken.md) repeats this as an experiment, with better rules.

Two correct readings are often possible. The expected tones are therefore a small set of accepted ones, not always one.

## Measuring pitch

Praat with its default settings, as in the plot above, has known problems, from the review of July 2026:

| Problem | What one sees | Remedy |
| --- | --- | --- |
| Octave errors and creaky voice, mostly in the third tone | A stray dot near 75 Hz under 喜 | Two passes: estimate the speaker's range, then search only between 0.75 × the first quartile and 1.5 × the third (after De Looze and Hirst). Drop frames with weak voicing |
| Consonants bend the start of a syllable | Wrong shape in the first 30 to 50 ms | Use only the final, the part of the syllable that carries the tone |
| Jitter and small gaps | Wiggly, broken lines | A median over 3 to 5 frames; bridge gaps under 50 ms inside a syllable |
| Hertz from zero | All tone movement squeezed into a third of the plot | Semitones around the speaker's median |
| Trimming silence at 20 dB | Quiet starts (x, h) and creaky ends may be cut | About 30 dB, with 100 ms kept on both sides |

The numbers are starting points, to be checked in [Plan 04](../plans/04-pitch-per-syllable.md).

**The learner's range.** One short phrase says little about a voice. A phrase of only high tones would be drawn in the middle. The range should come from several recordings of the same person.

## Showing it

1. **What was expected:** each character with its syllable, coloured by the tone as spoken, with a small mark where it differs from the dictionary ("3→2").
2. **The shape to aim for:** first a template, later the curve of a reference voice, stretched to the same syllable so that speed does not matter.
3. **The verdict,** and the sound to practise.

[Acervo](https://github.com/anton-dergunov/acervo-llm-dictionary/blob/main/docs/features/articles.md) draws a syllable and a small tone contour over each character, in colours that Pleco and MDBG made familiar: 1 red, 2 orange, 3 green, 4 blue,
neutral grey. This project uses the same look, except that Acervo shows dictionary tones on purpose.

## Does seeing pitch help?

Studies say yes, for learners of Mandarin. They were collected in July 2026 and have not been read again for this document:
[tone feedback with Praat](https://www.researchgate.net/publication/358658691_Computer-aided_feedback_on_the_pronunciation_of_Mandarin_Chinese_tones_using_Praat_to_promote_multimedia_foreign_language_learning),
[self-directed training against listen-and-repeat (2025)](https://www.researchgate.net/publication/396240483_Enhancing_Mandarin_tone_acquisition_Computer-assisted_pronunciation_training_in_self-directed_L2_learning),
[a trial of multimodal tone training (2025)](https://www.tandfonline.com/doi/full/10.1080/09588221.2025.2571696), and
[visualizations made by learners](https://www.researchgate.net/publication/277655376_Acquisition_of_L2_Mandarin_Chinese_tones_with_learner-created_tone_visualizations).
