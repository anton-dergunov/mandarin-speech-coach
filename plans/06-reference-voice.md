# Plan 06: Reference voice

**Status:** Built. **Waiting** for the owner to hear ten phrases in the app; then this plan is deleted. **Depends on:** nothing open.

## Outcome

Every phrase can be heard, spoken well, **before** one says it and after. Your curve lies over the reference, syllable by syllable, and a tap on a syllable plays yours and then theirs.

This also answers "what should it look like?" better than a drawn shape: like this voice, tone changes included.

## Decided by the owner, 29 December 2026

- **The best voice wins, also if it is Google's.** The text of a phrase may then go to Google, recordings never. Without network or login the local voice speaks.
- **The voice can be chosen in the page's settings,** per device, from all eight, best first. A phone will have other choices later.
- **Slow and clear comes first.** That is what the owner's marks followed.
- **Columns:** your curve, the reference as a thin dark line, the pale band behind both.
- **All listening and labelling is done in Goldset.**

## A. Choose the voice

- [x] Record 20 phrases with six systems, check them by program, make mistakes on purpose, compare the two readings of a character. See the [report](../experiments/reference-voice/README.md).
- [x] Publish the listening in Goldset.
- [x] The owner has listened: **Gemini 2.5 Kore is the default, Kokoro `zm_029` the local voice.**
- [x] **A second listening,** 28 screens: is there a local voice that is slow by nature? **Kokoro `zm_052` is the local voice now;** the slowest, `zm_080`, came last.
- [x] `goldset_task.py pull --task slow` and `reference_run.py report`, then decide by `slow_voices` in `config.json`. If `zm_080` or `zm_052` wins, it becomes the first local voice in `VOICES`, with its range from `pitch.measure_voice` over the 20 phrases. Finish the report.

## B. Library and server

Done: `reference.py`, `google_voices.py`, `google_login.py`, `kokoro_voices.py` and four routes. What they do is in [`docs/design.md`](../docs/design.md#the-reference-voice).

| Route | Answer |
| --- | --- |
| `GET /api/voices` | All voices, the default first, and whether each can say *new* phrases now |
| `POST /api/references` `{phrase, voice}` | Makes or finds the recording: its id, the voice that spoke, whether it is the fallback |
| `GET /api/references/{id}/sound` | The sound. Works while the speech model still loads |
| `GET /api/references/{id}/analysis` | Like that of an attempt, with the voice's own range |

## C. The page

- [x] **Listen first:** before the first attempt ▶ plays the phrase, and a tap on a column plays that syllable. Today a column can be tapped only after an attempt.
- [x] **When a recording is made:** on ▶, on a tap on a column, on record, or on choosing an example. Not while typing, or half-typed phrases would go to Google.
- [x] **Overlay:** both curves have 20 points over the voiced part, in semitones around each speaker's own median, so they need no more stretching. A missing syllable shows the reference alone, an added one none. Where the reference took another accepted tone than the learner, the details say so.
- [x] **Compare by ear:** a tap on a column plays yours, then theirs. Keys: `P` and `R` for the phrase, with `Shift` for the syllable. In the details "▶ You" and "▶ Reference" stand side by side, with a switch "syllable / word", because one syllable cut from speech sounds strange.
- [x] **Slower:** 1×, 0.75×, 0.5×, key `S`, for both voices, without changing the pitch (`preservesPitch`). Stretched speech can sound metallic, so [Plan 11](11-phrases.md) will take a slow recording where there is one.
- [x] **Settings:** a small panel with the voices in the order of `/api/voices`: automatic, or one by name, marked "on this computer" or "Google: the text of the phrase is sent". Kept in the browser. If the fallback spoke, the page says so once.

## Tests

Of the web app: columns before an attempt; yours then theirs with the right times at different speeds, with a missing and an added syllable; keys; slow playback; remembered settings; an unfinished phrase is never sent; practising works when the reference fails.

## Risks

- A synthetic voice is the model for the learner's ear. That is why the choice is checked twice, and why a native speaker should hear the final phrases one day.
- Copying one voice too closely is no goal. The overlay shows; it does not score.

## Done when

- [x] The overlay of ten phrases has been looked at at phone and laptop width.
- [ ] **The owner has heard them in the app,** also slower.
- [x] With the network off the local voice speaks, and the page says so.
- [x] `README.md` (with a new picture) and `docs/design.md` say what is true.
- [ ] This plan is deleted, with the links to it in the roadmap and in Plans 10 and 14.
