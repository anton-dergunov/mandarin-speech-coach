# Plan 06: Reference voice

**Status:** Planned. **Depends on:** nothing open. **Needs the owner:** choose the voice by ear.

## Outcome

Every phrase can be heard, spoken well, **before** one says it and after. Your curve lies over the reference, syllable by syllable, and a tap on a syllable plays yours and then theirs.

This also answers "what should it look like?" better than a drawn shape: like this voice, tone changes included.

## Steps

- [ ] **Choose a voice.** Four candidates, 20 phrases: Kokoro (local, open), Google Cloud WaveNet or a newer Google voice (Acervo uses them already), one more open model of the day. For each phrase check by program that the sounds are right (our own model hears the target) and the tones match the accepted ones. Then the owner listens blind and picks among those that pass.
  A male and a female voice, if possible.
- [ ] **The voice must be right more often than our check is wrong.** Look at every phrase where they disagree. A synthesizer that says 了 as `liǎo` teaches a mistake.
- [ ] **Store** a recording once per phrase and voice, with its `Analysis`, model and settings. A phrase typed by the user gets one on first use. Without a network or a key, the local voice speaks.
- [ ] **Overlay:** both curves on the learner's time, each reference syllable stretched to the learner's syllable, in semitones around each speaker's own median.
- [ ] **Listen first:** before the first attempt, ▶ plays the whole phrase, and a tap on a column plays that syllable. Today a column can be tapped only after an attempt.
- [ ] **Compare by ear:** yours, then theirs, for the whole phrase and for one syllable, each with one tap and one key. In the details of a syllable "▶ You" and "▶ Reference" stand side by side.
- [ ] **Playback** of single syllables: 30 ms more on each side, soft edges. One syllable cut from speech sounds strange, so offer the word as well.
- [ ] **Slower speech** (0.75× and 0.5×) without changing the pitch, by the browser, for the reference voice and for one's own recording.

## Tests

Mapping of times when speeds differ and when a syllable is missing; cache by phrase, voice and version; the overlay from stored results.

## Risks

- A synthetic voice is the model for the learner's ear. That is why the choice is checked twice, and why a native speaker should hear the final phrases one day.
- Copying one voice too closely is no goal. The overlay shows; it does not score.

## Done when

The voice is chosen, with the comparison in `experiments/reference-voice/`, and the overlay of ten phrases has been looked at on the phone.
