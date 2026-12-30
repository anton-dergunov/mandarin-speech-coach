# Plan 16: Progress, and what to practise next

**Status:** Planned. **Depends on:** nothing open; exercises are better after [11](11-phrases.md). **Needs the owner:** a week of use.

## Outcome

The app remembers how practice went, shows which sounds and tones are still hard and which have improved, and offers phrases for the hard ones.

| Sound | Said | Heard differently | Heard as | Last 20 |
| --- | ---: | ---: | --- | --- |
| **q** | 34 | 21 | j 14, x 5, t 2 | fewer |
| **zh** | 18 | 3 | z 2, j 1 | the same |

*(Invented numbers.)*

## Steps

- [ ] **Keep results, without sound,** on the computer where the analysis runs, in the ignored `data/`: time, phrase, for each syllable what was to be said and what was heard, the pitch, and the model with its version. So far the server writes nothing to disk: say in the page and in the README what is kept, and delete it with one tap. Recordings are a separate switch, off at first ([Plan 13](13-where-the-app-runs.md)).
- [ ] **Leave attempts out:** those with nothing heard, those where most syllables are missing, and any that the learner removes, for example because somebody else spoke.
- [ ] **The table of misheard sounds:** initials, finals and tones apart, how often said, how often heard differently, and **heard as what**. A tap shows the attempts behind a number, and leads to its page in the [guide](../docs/design.md#the-guide-to-sounds-and-tones). Tones also in pairs, as a map of the 20 combinations.
- [ ] **Better or not?** The last 20 times against the 20 before. Under 20 there is no answer, and the page says so.
- [ ] **The model's own mistakes** are in these numbers too. Show beside each sound how often it is heard differently from *native* speakers, which the [test sets](../experiments/test-sets/README.md#correct-tones-of-native-speakers-called-wrong) can count: over 20% of the tones at normal speed, sound by sound not counted yet. A sound that the model often mishears must not look like the learner's weakness.
- [ ] **History of a phrase:** the last attempts with small curves, first and latest side by side; playable if recordings are kept.
- [ ] **What next?** Phrases from [Plan 11](11-phrases.md) for the hardest sounds and tone pairs, mixed with some that went well, and returning after a few days. A simple count first, no learning algorithm.

## Left out

Points, streaks, reminders, one overall score.

## Tests

The counts from stored results, with a missing and an added syllable. History survives an update of the model: old results keep the version that made them, and are not mixed with new ones in a comparison. Deleting really deletes.

## Done when

After a week the owner names the three hardest sounds from the table, agrees with them, and has practised them with what the page offered.
