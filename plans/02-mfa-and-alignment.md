# Plan 02: Montreal aligner in Docker, and the first alignment numbers

**Status:** Planned. **Depends on:** nothing open. **Needs the owner:** no.

## Outcome

1. The Montreal Forced Aligner (MFA) runs with one command, exact versions fixed, nothing installed on the laptop but Docker. It is a measuring tool only.
2. An experiment says how exact our alignment is for syllables and finals, and whether another aligner should replace it.

## Why

Installing MFA by hand cost a lot of time before. And pitch is read inside the borders that alignment gives ([Plan 04](04-pitch-per-syllable.md)), so their error must be known first. Earlier numbers are for
[whole words of one speaker](../docs/models-and-data.md#alignment-what-is-known).

## Steps

- [ ] **Image** `tools/mfa/`: the official `mmcauliffe/montreal-forced-aligner` at a fixed version (3.4.5 was the newest on 28 December 2026) with the `mandarin_mfa` model and dictionary 3.0 inside and the tokenizer packages pinned.
  It exists **for Intel processors only**, so on a Mac with Apple silicon it runs emulated. If that fails or is far too slow, build from conda-forge for ARM; if that fails too, use a Kaggle or Intel machine.
- [ ] **Command:** a folder of recordings with their texts in, TextGrids out. Many files in one start, since starting is the slow part. Colima only shares the home folder, so inputs must lie there.
- [ ] **Reader** for words and phones, and a mapping from MFA's phones to initials and finals.
- [ ] **Experiment** `experiments/alignment/`:
  - *Hand-checked times:* 500 sentences of CSMSC. `spoken-usage-retrieval` keeps a local copy in its ignored `data/experiments/chinese-word-timing/csmsc`; its `run_timing.py` shows how to fetch it.
  - *Systems:* ours, MFA, Qwen3, MMS. For ours also the border inside a gap (`BORDER`, 0.8), the shortest pause and the longest growth. The [first look](../docs/models-and-data.md#how-ours-works) used 150 of the 636 sentences that are there, so choose on some sentences and report on others.
  - *Other voices:* on 50 learners' sentences of OMPAL nobody marked times. There, report how far ours is from MFA, and look at the 20 worst.
  - *Numbers:* median and 95th percentile error of syllable starts and ends, the share within 50 ms, a constant offset if there is one, failures (a third of the sentences have a character that the baseline does not know), seconds per second of audio, memory.
- [ ] **Decide** by the rule below, and write the result into `docs/models-and-data.md`.

## The rule, fixed in advance

Our alignment stays if at least 90% of syllable borders are within 50 ms on CSMSC, after removing a constant offset. If it fails, take the best system that passes, may be used in an open app, and answers in under a second; MMS may not (non-commercial).
If none passes, continue with the best one and give the pinyin model of [Plan 09](09-pinyin-model.md) the job of being better.

## Tests

Phone mapping over all syllables of the dictionary; the TextGrid reader on a stored file. The image is built by hand, not in CI.

## Done when

The report is in the index, the decision is made, and a second run of the image gives the same TextGrids.
