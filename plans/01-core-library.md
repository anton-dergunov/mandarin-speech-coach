# Plan 01: Clean core library

**Status:** Planned. **Depends on:** nothing. **Needs the owner:** no.

## Outcome

A small, tested Python library replaces the prototype. Given a recording and a phrase, it says what was heard in pinyin, how that differs from the target, and when each character was said:

```bash
uv run speech-coach analyze recording.wav 我喜欢机器学习
```

There is no web interface until [Plan 05](05-server-and-app.md).

## Why start over

The prototype cannot start (its environment points to a Python that is gone), its aligner is [wrong](../docs/models-and-data.md#the-prototypes-aligner), and little else is worth keeping. Seen while reading it:

- The package lists only its top folder, so an installed copy lacks all of its modules.
- All models load at start, even those not used. `alignment/mfa` imports Gradio inside the library.
- Tones are matched to characters by position, so one missing segment colours all the others wrongly, and one too many crashes.
- Every analysis leaves a temporary file behind.
- The Docker image downloads the models as one user and runs as another, with another cache folder.

## Steps

- [ ] **Delete** `apps/`, the `asr`, `alignment`, `visualization` and `models` modules, `Dockerfile`, `docker-compose.yml`, `.dockerignore`, and the tests that go with them. Move `assets/demo.png` along with whatever still needs it: `docs/tones-and-pitch.md` shows it.
- [ ] **Project setup** as in `spoken-usage-retrieval`: `uv` with a lock file, hatchling, Python 3.12 or later, ruff, mypy, pytest, a `LICENSE` file (MIT is declared, the file is missing), and one CI job that runs them all without models.
- [ ] **Types.** `Analysis` and its parts, as [the design](../docs/design.md#architecture) describes, frozen dataclasses, with JSON out. Only the fields that this plan fills.
- [ ] **Audio.** Read any format that a browser records (WebM/Opus, MP4/AAC) and WAV, MP3, through ffmpeg, into 16 kHz mono in memory. No temporary files. Trim silence more gently than before (about 30 dB, keep 100 ms) and keep the offset, so that times refer to the original recording. Say plainly when a recording is empty or silent.
- [ ] **Text.** Split a phrase into characters with their syllables; keep punctuation as a phrase break; refuse what the model cannot spell, naming the character. Take `pinyin.py` and its test vectors from Acervo where they fit.
- [ ] **Acoustic model.** The baseline `wav2vec2-large-xlsr-53-chinese-zh-cn` behind a small interface: audio in, log-probabilities, frame length and vocabulary out. Loaded on first use, revision pinned.
- [ ] **Alignment** with `torchaudio.functional.forced_align`. Extend each character to the middle of the gap to its neighbour, because CTC models answer in short spikes; a real pause stays a pause. Confidence is the mean probability of its frames.
- [ ] **What was heard.** The best path without a language model, from the same pass, as characters and as pinyin.
- [ ] **Difference.** Line up heard and target **syllables** by edit distance, so that 是 heard as 事 is no mistake, and mark wrong initial, final, tone, missing, added.
- [ ] **Command** `speech-coach analyze`, with a readable table and `--json`.
- [ ] **Replace `samples/example.wav`** by a few phrases spoken by Kokoro (Apache 2.0), with a note on origin and licence. The owner's older samples stay in the ignored `private/`.
- [ ] **README** rewritten: what it is, how to install, one example, where the plans are.

## Tests

- Alignment on artificial log-probabilities with known times: pauses, no pauses, a character twice in a row, a phrase that ends on a character, more characters than frames (a clear error). These are the cases on which the prototype failed.
- Difference: homophones, one wrong tone, a missing and an added syllable, nothing heard.
- Audio: each format, stereo, 48 kHz, silence, empty file, offset after trimming.
- **Regression:** the Kokoro phrases with stored results, times within 50 ms. Marked as slow, run locally, because CI has no model.

## Done when

All checks pass on a fresh clone, no trace of Gradio, Whisper or the old aligner is left, and `analyze` on the test phrases shows every character once, in order, with believable times.
