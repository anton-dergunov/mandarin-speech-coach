# Plan 09: Pinyin model on Kaggle

**Status:** Planned. **Depends on:** [08](08-tone-classifier.md) for the practice. **Who writes:** the owner writes the PyTorch ([how](README.md#pytorch-parts)) and starts the Kaggle sessions.

Several sessions, one for each step.

## Outcome

One model of base size replaces the large ready-made one. It writes the **sounds** that it heard, as initials and tonal finals (`x ue2 x i2`), not characters. One pass gives what was heard, the borders of each initial and final, and a probability for every sound.

**Why:** characters hide the sound, and the ready-made model leans towards plausible ones. About 95 instead of 315 million parameters also make it faster, and a phone may become possible.

## Steps

- [ ] **Kaggle setup (Claude).** Take over `scripts/kaggle_session.py`, the bucket script and its test from `task-concept-retrieval`, and write `docs/kaggle.md` from [its rules](https://github.com/anton-dergunov/task-concept-retrieval/blob/main/docs/f1-kaggle-run.md): interactive sessions that save, upload and end by themselves; a queue per GPU; runs that pause and resume.
  A session with a fake training of two minutes proves the way there and back.
- [ ] **Data (Claude).** AISHELL-3 is 19 GB packed, so it is prepared on Kaggle as a private dataset and never copied to the laptop. Split by speaker, without the 25 in [`reserved.json`](../experiments/test-sets/reserved.json). Units: 21 initials, the finals with their tones, silence. Decide whether targets are dictionary or spoken tones; spoken is what the model hears.
- [ ] **Exercises (the owner):**
  1. A data collator for sound of different lengths, and why the attention mask matters.
  2. A new output layer on `chinese-wav2vec2-base` and the CTC loss; what `input_lengths` must be after the convolutions.
  3. The training loop: mixed precision, gradient accumulation, warm-up, a lower rate for the pretrained part, clipping. **Learn 20 utterances by heart** first.
  4. Phone error rate and its parts: initials, finals, tones.
  5. Resume after a pause without a jump in the loss.
- [ ] **Pilot:** 30 minutes on one GPU, to measure steps per second and memory. Only then plan the real run. No estimate before that.
- [ ] **Main runs,** within the week's 40 GPU hours: wav2vec2 on one GPU, HuBERT on the other, otherwise the same. Then one question at a time: frozen lower layers, more data from AISHELL-1, noise and phone microphones, **tones separate from finals**.
- [ ] **Peaks.** CTC models answer in short spikes, which is bad for borders. If alignment suffers, compare a known remedy (label priors) with the widening in `alignment.py`.
- [ ] **Measure** on the laptop: [`experiments/alignment`](../experiments/alignment/README.md) for borders, [`experiments/test-sets`](../experiments/test-sets/README.md) for verdicts, plus speed and memory. Beside it: the ready-made model with characters turned into pinyin, and the ready pinyin model `snu-nia-12`, both already measured there. Include native speech at normal speed, and third tones called second.
- [ ] **Another reading of the same character:** does the model notice 长 said as `zhǎng` where `cháng` is meant? The ready-made model cannot: it writes 长 for both, and the library reads it as we expect. With mistakes made on purpose it noticed [1 of 16 such cases, but 22 of 24 others](../experiments/reference-voice/README.md#what-the-check-notices).
  - **Test:** the 200 recordings of that experiment, ten voices with ten such syllables, each said in both readings. Count the wrong readings noticed, and the right ones called wrong. The sound is not in git; the report has the commands to make it again.
  - Compare what was heard with the target **as pinyin**. If the app goes through characters anywhere, the blind spot stays, however good the model is.
- [ ] **Fit for a phone?** Export to ONNX, and give size, time and the numbers of the test sets at 32, 16 and 8 bit. [Plan 13](13-where-the-app-runs.md) decides with them where the app runs.
- [ ] **Publish** weights and a model card on Hugging Face, if it is better. The owner decides.

## The rule

It replaces the baseline if, on OMPAL's test half, it finds more mistakes at the same false alarms, native speech at normal speed is not blamed more often, borders are no worse on CSMSC, and it is at least twice as fast. If verdicts are better and speed is not, it may still ship.

**What the ready pinyin model reaches:** [45% of the wrong tones](../experiments/test-sets/README.md) where one teacher finds 57% and the present model 42%. So such a model is not a jump by itself. It is three times as large as ours will be, so matching it is a good result; beating it needs more than the same recipe.

## If it fails

Native speakers' recordings hold no learners' mistakes, so the model may push what it hears to the nearest correct sound. Remedies, in this order: mistakes made on purpose in the *text* (train on "is this what was said?"), learners' speech from OMPAL's development half, a model that compares with the reference recording. Each is a decision, not an automatism.

## Done when

The report is in the index, the app uses the better model, and `docs/models-and-data.md` says which and why. The report also says how many wrong readings of a character are noticed now, beside the 1 of 16.
