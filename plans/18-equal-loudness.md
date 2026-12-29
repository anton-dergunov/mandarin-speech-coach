# Plan 18: Own voice and reference equally loud

**Status:** Planned. **Depends on:** nothing. **Needs the owner:** about 15 minutes of listening, on the devices in use.

## Why

After an attempt a tap plays yours, then the reference. The owner hears the own voice as louder, and turning it down twice did not cure that. A loudness meter says the opposite. Until we know why, every other number is a guess.

## What is known, 29 December 2026

- `levelled()` in `web/src/player.ts` brings the loud part of a recording (within 12 decibels of its loudest moment) to one level. Then `OWN_VOLUME` in `App.tsx` lowers one's own by 4 decibels.
- In one quiet recording of the owner's, made with another program, the speech lay about 3 decibels **below** the reference voices when `OWN_VOLUME` was still at 2. The measure was weighted like hearing (ITU-R BS.1770).
- That recording had to be made 6 times louder, and the noise of the room with it. Its syllables differed among themselves by up to 10 decibels.
- No recording made by the page itself has been measured.

## Possible causes

1. **One syllable is played, but the whole recording was levelled.** A loud syllable then stays loud beside the same one of an even reference voice.
2. **The noise of the room** is heard as loudness. The reference voices have almost none.
3. **The device:** headphones may switch to another mode or volume while the microphone is on, and back later.
4. **The browser** changes the recording (another gain, a lower rate) in a way that the other program does not.
5. **One's own voice** simply seems louder or stranger than it is. Then only the ear can set the number.

## Steps

- [ ] Keep five attempts made in the page, quiet and loud, in `private/`. Measure them as the player plays them: whole, by word and by syllable, beside the reference of the same phrase.
- [ ] **Match by ear, blind.** A small tool plays the reference, then the attempt at a random level that it does not show. The owner presses louder or quieter until both are equal, ten times or more, on speakers and on headphones. Add pairs of two reference voices as a control: they show how exact this ear is.
- [ ] Compare the matched levels with what each measure predicts. Take the simplest measure that explains them, and correct the cause and not the symptom: for the first one that is levelling what is played, not the whole recording.
- [ ] Set or remove `OWN_VOLUME`, add a test for what was wrong, and update `docs/design.md`.

## Done when

In ten blind pairs the owner calls the own voice louder about as often as the reference.
