# Plan 17: The owner's voice

**Status:** Planned. **Depends on:** nothing open; better after [08](08-tone-classifier.md), and with the phrases of [11](11-phrases.md). **Needs the owner:** one sitting of about half an hour.

## Outcome

It is known whether the app works for the person who uses it: this voice, these devices, this room. The other test sets hold French learners and native speakers, none of them on the owner's phone.

## What these recordings are, and are not

The owner is a beginner who never had a teacher. Nobody knows which syllables in a recording are right, the owner included. So they are **attempts**:

- **never correct speech:** a syllable that the app calls wrong is not a false alarm;
- **never known mistakes:** a mistake made on purpose tells something only if everything else is right, and nobody can promise that. Mistakes with a known answer come from [synthetic voices](../experiments/reference-voice/README.md#what-the-check-notices) and from OMPAL's teachers;
- **never training data.**

They stay in the ignored `private/`. Reports give numbers only.

## What can be measured without a judge

- [ ] **Choose about 30 phrases:** short and easy, 2 to 6 syllables, everyday words, with every tone at the beginning, inside and at the end. Written down before recording.
- [ ] **Is everything found?** Syllables that were not found, syllables without a pitch curve, octave leaps, the range of the voice, the noise of the room. Beside them the same numbers for OMPAL's learners.
- [ ] **Does it answer the same twice?** Ten of the phrases three times in a row. The attempts differ a little, so some answers may too. How many syllables change from "fine" to "off"? Compare with learners who say a sentence more than once, if OMPAL has any.
- [ ] **Do two devices agree?** Phone and laptop record the *same* attempt at the same time. Here every difference comes from the app, not from the speaker. This is the strictest test in this plan.
- [ ] **The same phrases again after some months,** as a first look at progress. It shows a change, not whether the change is good.

## A judge, later and optional

- [ ] **A teacher marks each syllable** right or wrong for consonant, vowel and tone, as in OMPAL. An hour with a tutor may be enough for 30 phrases. Only this tells whether the verdicts are right *for this voice*. One teacher is no truth either: two agree only moderately ([numbers](../docs/models-and-data.md#how-well-experts-agree)).

## Other apps on the same recordings

- [ ] **Ten recordings to three apps** ([list](../docs/similar-projects.md)), if the owner wants to. Play them recordings of OMPAL in which all three teachers marked the same mistakes, instead of the owner's voice: then it is known what an app should find. A loudspeaker and a microphone lie between, so take some correct sentences too, and check that the app hears those as correct.

## Done when

The numbers without a judge are in a short report, and what goes wrong only on the owner's devices has become a fix or a step in another plan.
