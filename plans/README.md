# Roadmap

Open work only. Each plan fits one focused session, or a few. A finished plan is deleted once everything lasting in it has moved to [`docs/`](../docs/design.md) or
[`experiments/`](../experiments/index.md). Git keeps the text, and numbers are not reused.

**Where things stand (28 December 2026):** the clean library replaced the prototype. `speech-coach analyze` says what was heard, how it differs from the target, and when each syllable was said, which is [exact to 50 ms](../experiments/alignment/README.md) for 97% of the borders on clean speech. It expects the tones that people [really use](../experiments/spoken-tones/README.md), right for 98.6% of the syllables. It measures the [pitch](../experiments/pitch/README.md) of every syllable and shows it beside that of native speakers. The library is complete for now; next come the app and models of our own.

**Next: Plan 05,** or 07 to begin with the models.

## Open plans

| Plan | Status | Depends on | Who writes | Needs the owner |
| --- | --- | --- | --- | --- |
| [05 · Server and phone app](05-server-and-app.md) | Planned | – | Claude | **First use**, on the phone |
| [06 · Reference voice](06-reference-voice.md) | Planned | 05 | Claude | Choose the voice, by ear |
| [07 · Test sets for judging](07-test-sets.md) | Planned | – | Claude | Record about 60 phrases |
| [08 · Tone classifier](08-tone-classifier.md) | Planned | 07 | **The owner writes the PyTorch** | The exercise |
| [09 · Pinyin model on Kaggle](09-pinyin-model.md) | Planned | 07, 08 | **The owner writes the PyTorch** | The exercise, and the Kaggle runs |
| [10 · Verdict and guidance](10-verdict-and-guidance.md) | Planned | 06, 08; better with 09 | Claude | A week of use |
| [11 · Phrases and progress](11-phrases-and-progress.md) | Planned | 05 | Claude | Choose phrases |
| [12 · Characters that the baseline does not know](12-unknown-characters.md) | Optional | –; better after 07 | Claude | – |
| [13 · Words that the tone rules do not know](13-word-splitting.md) | Planned, small | –; best before 11 | Claude | – |

**Order.** The app (05, 06, 11) and the models (07, 08, 09) do not depend on each other and can alternate. 10 joins them. 12 is a stopgap until 09, only if it is needed. 13 mends a mistake in the tone rules and fits in at any time.

Statuses: `Planned`, `In progress`, `Blocked`, `Waiting` (for a stated reason), `Optional`, `Later`.

## How to use these plans

1. Take a plan whose dependencies are done. Read the documents it names, and the code as it is now.
2. **Build for the target, not for today.** The app need not run before Plan 05, and nothing has to stay compatible. Remove what is replaced in the same change.
3. **Leave a good state.** Whatever exists works, has tests, and passes the checks. Fixed bugs get a test that would have caught them.
4. Keep it small. No options, layers or settings for needs that have not appeared.
5. A model or tool named in a plan is a researched start, not a promise. Check its state and licence again when the session begins.
6. Write the rule for a decision before looking at the results. An experiment may end with "no".
7. At the end, tick the steps, update this table, and move lasting facts to `docs/`.

## PyTorch parts

In Plans 08 and 09 the owner writes the dataset, the model, the loss, the training loop and the metrics, as practice. Claude:

- prepares the data, the configuration, the Kaggle session and the reports;
- gives a **task card** for each part: the goal, the shapes going in and out, what to look up, common mistakes, and a small test that passes when it is right;
- reviews what was written: first whether it is correct, then how it would usually be written, and why;
- **does not show the solution unless asked.** Hints come in steps: a question, then a pointer, then a sketch.

## Later, not planned

- **Models on the phone** (ONNX in the browser), so that the laptop can stay off. Realistic for the tone classifier; the pinyin model must first prove its worth.
- **A model made only for mispronunciations,** if the verdicts of Plan 10 are not good enough on OMPAL.
- **A native speaker's check** of phrases, reference recordings and verdicts.
- **A public write-up:** the model cards, the error rates, and what was learned.
- **Practising words from [Acervo](https://github.com/anton-dergunov/acervo-llm-dictionary).** It left scoring the learner's speech out on purpose, as a product of its own. This is that product.
- **Comparison with a paid service** on OMPAL.
