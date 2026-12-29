# Plan 06: Reference voice

**Status:** In progress. The voices are recorded and checked; the choice waits for the owner's listening in Goldset. **Depends on:** nothing open.

## Outcome

Every phrase can be heard, spoken well, **before** one says it and after. Your curve lies over the reference, syllable by syllable, and a tap on a syllable plays yours and then theirs.

This also answers "what should it look like?" better than a drawn shape: like this voice, tone changes included.

## Decided by the owner, 29 December 2026

- **The best voice wins, also if it is Google's.** The text of a phrase may then go to Google, recordings never. Without network or login the local voice speaks.
- **The voice can be chosen in the page's settings,** per device. A phone will have other choices later.
- **Columns:** your curve, the reference as a thin dark line, the pale band behind both.
- **All listening and labelling is done in Goldset.**

## A. Choose the voice

- [x] Record 20 phrases with six systems, check them by program, make mistakes on purpose, compare the two readings of a character. See the [report](../experiments/reference-voice/README.md).
- [x] Publish the listening in Goldset.
- [ ] **The owner listens:** 23 screens, about 15 minutes.
- [ ] `goldset_task.py pull`, then decide by the rules in `config.json`. **Do not run `build` before that:** it replaces the key to the answers.
- [ ] Measure the median and range of each kept voice over all its phrases with `pitch.measure_voice`. One short phrase alone is off by up to 2.5 semitones.
- [ ] Finish the report, its line in `experiments/index.md`, and suggest a commit.

## B. Library and server

- [ ] **`reference.py`:** a short table of the kept voices (id, name, woman or man, `local` or `google`, `pitch.Voice`), and `speak(syllables, voice)`, which turns `PhraseSyllable`s into phonemes or SSML. The experiment's `voices_*.py` show how. Nothing is loaded on import; the packages are an extra, `voice`.
- [ ] **The store:** `data/references/<digest>.flac` and a small JSON. The digest is of phrase, spoken tones, voice, model and settings, so nothing is made twice. The `Analysis` is **not** stored: it takes 0.1 to 0.2 s and would be outdated by every improvement.
- [ ] **Fallback only from Google to local, never the other way.** Who picks a local voice sends nothing. The answer names the voice that really spoke. A fallback is stored under the local voice, so Google is tried again next time.
- [ ] **Routes.** Making a recording has a worker of its own, so it does not hold up an analysis.

  | Route | Answer |
  | --- | --- |
  | `GET /api/voices` | The voices that can speak now, the default first |
  | `POST /api/references` `{phrase, voice}` | Makes or finds the recording: its id, the voice, whether it is the fallback |
  | `GET /api/references/{id}/sound` | The sound. Works while the speech model still loads |
  | `GET /api/references/{id}/analysis` | With the voice's fixed range; never added to the learner's remembered voice |

- [ ] **Google login:** application default credentials, and the project from an environment variable. If they cannot use that project, ask the owner to sign in; do not change the login.

`PhraseSyllable.word`, the number of its word, exists already, for "play the word".

## C. The page

- [ ] **Listen first:** before the first attempt ▶ plays the phrase, and a tap on a column plays that syllable. Today a column can be tapped only after an attempt.
- [ ] **When a recording is made:** on ▶, on a tap on a column, on record, or on choosing an example. Not while typing, or half-typed phrases would go to Google.
- [ ] **Overlay:** both curves have 20 points over the voiced part, in semitones around each speaker's own median, so they need no more stretching. A missing syllable shows the reference alone, an added one none. Where the reference took another accepted tone than the learner, the details say so.
- [ ] **Compare by ear:** a tap on a column plays yours, then theirs. Keys: `P` and `R` for the phrase, with `Shift` for the syllable. In the details "▶ You" and "▶ Reference" stand side by side, with a switch "syllable / word", because one syllable cut from speech sounds strange.
- [ ] **Slower:** 1×, 0.75×, 0.5×, key `S`, for both voices, without changing the pitch (`preservesPitch`).
- [ ] **Settings:** a small panel with the voice: automatic, or one by name, marked "on this computer" or "Google: the text of the phrase is sent". Kept in the browser. If the fallback spoke, the page says so once.

## Tests

- **Python:** pinyin and SSML for 一, 不, chains of third tones, ü and neutral tones; the store (same phrase once, other voice or tones anew, no network → local, then Google again); a local choice never calls Google; routes and bad ids; references do not change the learner's voice. Models and network are faked, sound is artificial.
- **Web:** columns before an attempt; yours then theirs with the right times at different speeds, with a missing and an added syllable; keys; slow playback; remembered settings; an unfinished phrase is never sent; practising works when the reference fails.

## Risks

- A synthetic voice is the model for the learner's ear. That is why the choice is checked twice, and why a native speaker should hear the final phrases one day.
- Copying one voice too closely is no goal. The overlay shows; it does not score.

## Done when

- The voice is chosen, with the comparison in `experiments/reference-voice/`.
- The overlay of ten phrases has been looked at at phone and laptop width, and the owner has heard them in the app.
- With the network off the local voice speaks, and the page says so.
- `README.md` (what goes to Google, setup, picture; "nothing is written to disk" no longer holds for phrases), `docs/design.md`, `docs/models-and-data.md` and `samples/README.md` say what is true then, and this plan is deleted.
