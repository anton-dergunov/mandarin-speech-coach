# Plan 20: Listen to the doubted recordings

**Status:** Waiting, for a quiet time of the owner, for example a long journey. **Depends on:** the marks of [Plan 11](11-phrases.md). **Needs the owner:** listening, in portions of any size.

## Why

Programs checked the 6,510 clear recordings of the collection, and they overlook things. On 30 December 2026 the owner answered 37 of 354 questions and rejected 21 recordings. **Two of those were among the five answered that no program had doubted.** Five are too few for a share, but it means that a recording without a mark is not a proven one.

The owner decided the same day not to hold the recordings back: the app plays them, says that they are made by AI, and marks those that a program doubted. This plan makes the marks fewer and more reliable.

## Steps

- [ ] **Go on with the same task** in Goldset, `phrases-doubted`. The answered questions keep their answers, and the most doubtful come first. If slow recordings exist by then, their doubts become a task of their own.
- [ ] **A sample of recordings that nobody doubted:** about 100, drawn at random, by length and voice. They tell how many mistakes the checks overlook. That number decides whether the rest needs another kind of check.
- [ ] **Are doubts about Whisper alone worth a mark?** 219 recordings have one only because Whisper did not understand them alone. If the owner accepts nearly all of the first 40, drop this kind of doubt.
- [ ] **Charon first:** it is the default voice now, so its mistakes are heard most. The pairs of the guide were approved in Kore's voice, and nobody has listened to them in Charon's.
- [ ] **A few questions twice,** to see how steady the answers are. The owner is a beginner and compares with other voices, so an answer is an impression and not a proof.
- [ ] **What the owner cannot decide** goes on the list for a native speaker in [Plan 19](19-check-the-texts.md).
- [ ] **After each portion:** `listen_task.py pull`, then `listen_task.py marks`. It stops at every note that is not "Use gemini": write into `experiments/phrases/decisions.json` what it means.

## Later, once it is decided [where the app runs](13-where-the-app-runs.md)

- [ ] **"This does not sound right":** a button beside a recording. It sends the phrase, the voice and an optional remark, and nothing about the learner. Then the recording is made again, replaced or removed. How it is sent depends on where the app runs, so it waits for that decision (the owner, 30 December 2026).

## Done when

Every marked recording has an answer, and the report says how many mistakes there are among those without a mark.
