# Plan 10: Verdict and guidance

**Status:** Planned. **Depends on:** [06](06-reference-voice.md), [08](08-tone-classifier.md); better with [09](09-pinyin-model.md). **Needs the owner:** a week of use.

## Outcome

Each syllable gets one of three answers: **fine**, **unsure**, **off**. With "off" comes one sentence that helps, and the sound to listen to:

> **器** sounded like tone 1. It should start high and fall steeply. ▶ yours ▶ reference

## Verdict

- [ ] **Combine** what is known: the tone classifier, the probability of each sound, the alignment's confidence. A logistic regression on OMPAL's development half is enough.
- [ ] **Thresholds** from there: "off" only where at most 2 of 100 correct syllables would get it, "unsure" up to 10 of 100. Measured once on the test half and on native speech, read **and at normal speed**: the limit of 2 holds for both. If fluent speech breaks it, the app says "unsure" more often there. If "off" then finds almost nothing, that is the result, and the thresholds are discussed with the owner, not moved quietly.
- [ ] **Bad recordings** get no verdict but a reason: too quiet, too noisy, another phrase, cut off. Also **a part said twice**: at least 7 of 50 learners' sentences had one, and then syllables are looked for in the wrong place ([evidence](../experiments/alignment/README.md#learners)).
- [ ] **At most two things per attempt.** The most certain and most important first: a wrong tone before a slightly late rise.
- [ ] **An accepted other reading is fine:** a full tone where a neutral one is usual (the library accepts it in words like 喜欢, but not yet in 桌子), another grouping of third tones.
- [ ] **State how sure the app is** in its own words on an "How good is this?" page, with the numbers and a link to the report.

## Guidance

- [ ] **Tones:** one sentence per pair (said, expected), 20 in all, with both contours.
- [ ] **Hear your mistake:** ▶ the reference voice with the tone you said, ▶ then with the right one. Same voice, same word, only the tone differs, so the ear can find the difference that the sentence describes. [tonemi](../docs/similar-projects.md#other-open-projects) does this for listening practice; its code has no licence, so only the idea is taken.
  - Move the pitch of the syllable in the reference recording with Praat (overlap-add), to a typical curve of the other tone in the same voice's range. The library does not use Praat: its licence is GPL 3, and pitch comes from SwiftF0. So make these recordings beforehand and store them, or look for another tool, before Praat becomes part of the app.
  - **Try it first** on 20 syllables, every pair (said, expected) once. The tone classifier must hear the intended tone, and the owner must too, without knowing which it is. Expect trouble with the third tone, which is also longer and often creaky.
  - Pairs that fail use a real recording of another word with that tone, or nothing. Only with "off", never with "unsure".
- [ ] **Sounds:** the table from Acervo's sound guide (`symbols.json`): how each initial and final is made, the nearest English sound, recordings under open licences. Keep the credits.
- [ ] **Pairs that learners confuse:** zh/j, ch/q, sh/x, z/zh, c/ch, s/sh, r/l, ü/u, -n/-ng. A verdict on one offers a word pair to practise.
- [ ] Texts are written once and committed, no model writes them while the app runs. A native speaker or teacher reads them when there is one; until then the page names its sources.

## Test by use

The owner practises for a week. After each verdict one tap says "agree" or "no". These are not true labels, because a learner cannot hear every mistake; they show **what annoys**. Listen again to every "no".

## Done when

The numbers on the test half are published, whatever they are, and after the week the owner would go on using it, or knows what is missing.
