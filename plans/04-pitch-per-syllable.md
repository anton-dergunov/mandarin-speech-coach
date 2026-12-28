# Plan 04: Pitch per syllable

**Status:** Planned. **Depends on:** nothing open. **Needs the owner:** no.

## Outcome

Each syllable has a clean pitch curve in semitones, an expected shape, and a distance between two readings of the same phrase. The curves serve the app (05), the overlay (06) and the tone classifier (08).

## Steps

- [ ] **Extract** with Praat (`praat-parselmouth`) in two passes, as [described](../docs/tones-and-pitch.md#measuring-pitch). Its licence is GPL 3, while this project is MIT: decide whether that is acceptable, or use another extractor. Compare with one neural extractor (for example FCPE or RMVPE; check state and licence) on creaky third tones, where Praat fails most.
- [ ] **Clean:** median over a few frames, bridge short gaps, drop frames with weak voicing. Keep the raw curve too.
- [ ] **Cut** to the final of each syllable. The baseline model aligns characters only. Its start plus the usual length of the initial is within 50 ms of the true final in [97.9% of cases](../experiments/alignment/README.md#where-the-final-begins); a fixed 30 ms only in 70.9%. Those lengths come from one studio speaker, and learners are slower, so also use where the voice begins.
- [ ] **Borders that cannot be trusted.** A syllable shorter than 60 ms was not found: give no curve for it and its neighbours, and say why. Try a limit for silence that follows each recording's own noise instead of a fixed −30 dB, which makes hissing initials late after a pause. Run `experiments/alignment` again to judge it.
- [ ] **Scale** to semitones around the speaker's median. The range comes from all recordings of a speaker when there are some, else from this one, and the result says which.
- [ ] **Expected shapes:** the average curve of each spoken tone, measured on AISHELL-3 or CSMSC with the tone before and after, instead of lines drawn by hand. Neutral tone by the tone before it. A third tone has two shapes: low, and the full one only last before a break. `Analysis` has what is needed: `spoken`, `break_after`, and the end of the phrase.
- [ ] **Distance** between two curves of a syllable, each stretched to 20 points: difference in height and in shape, kept apart. Plain distance first; time warping only if it is better, because it can hide a late rise.
- [ ] **A picture** from the command line (`--plot`), for reports and for looking at errors.

## Tests

- Artificial tones with known pitch: level, rising, falling, dipping, with gaps, with a jump by an octave.
- Unvoiced syllables, a whispered phrase, a syllable of three frames: no curve, and a reason instead of a crash.
- The same recording shifted by five semitones gives the same curves.

## Experiment

`experiments/pitch/`: on 300 sentences of CSMSC and the 82 native ones of OMPAL, how often does the nearest expected shape have the labelled tone? This simple rule is **the baseline that the classifier must beat**. Show 20 failures as pictures.

## Done when

The report is in the index, octave errors are gone from the example phrases, and the picture of 我喜欢机器学习 shows what the [explanation](../docs/tones-and-pitch.md#the-example-that-started-this) says.
