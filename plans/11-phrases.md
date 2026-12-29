# Plan 11: Phrases

**Status:** Planned. **Depends on:** nothing open. **Needs the owner:** look through the phrases.

## Outcome

There is always something sensible to practise: "words with q", "tone 2 before tone 4", "something easy". Today the page offers six examples in one menu.

## Steps

- [ ] **What a phrase practises is computed,** not written by hand: its initials, finals, tones as spoken, tone pairs and length all come from `parse_phrase`. So any phrase can be found by any of them, and [Plan 16](16-progress.md) can ask for "phrases with q".
- [ ] **The collection,** in one file in the repository. For each group at least five words of two syllables, and three short phrases that contain them:
  - **every initial,** those that are easily confused first: j q x, zh ch sh r, z c s, and the pairs with and without a puff of air, b/p, d/t, g/k;
  - **every final,** ü, e, -n and -ng first;
  - **tones in pairs:** 4 × 5 = 20 combinations, because mistakes depend on the neighbour. Third before third is said like second before third;
  - **pairs that differ in one sound:** the confusions listed in [Plan 14](14-difficult-sounds.md);
  - **everyday phrases:** about 50, from 3 to 10 characters.
- [ ] **Easy to hard,** in three steps, by a rule that can be written down: number of syllables, how common the words are (a word list with an open licence), and how many of the confusable sounds are in it.
- [ ] **Choosing on the page:** the menu becomes a panel. First what to practise (a sound, a tone pair, everyday), then the phrases from easy to hard. "Next" goes to the following phrase without opening it again.
- [ ] **Own phrases:** type or paste, keep, delete. They appear under the sounds that they contain, like all others.
- [ ] **Checked:** accepted tones (`parse_phrase`, by hand where the rules are wrong), characters that the present model knows, reference recording once [Plan 06](06-reference-voice.md) is done, and one look by the owner.
- [ ] **Words from Acervo,** read through its export, as a small test of whether the two belong together.

## Left out

Points, streaks, levels to unlock, reminders. A course.

## Tests

Every shipped phrase passes the program's check of characters, pinyin and tones. Every initial, final and tone pair has its phrases. What a phrase practises is right for examples such as 你好 (2-3, not 3-3).

## Done when

The owner can practise one chosen sound for ten minutes without typing a phrase.
