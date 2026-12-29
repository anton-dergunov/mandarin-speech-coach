# Roadmap

Open work only. Each plan fits one focused session, or a few. A finished plan is deleted once everything lasting in it has moved to [`docs/`](../docs/design.md) or
[`experiments/`](../experiments/index.md). Git keeps the text, and numbers are not reused.

**Where things stand (29 December 2026):** the clean library replaced the prototype, and a practice page in the browser shows what it finds. `speech-coach analyze` says what was heard, how it differs from the target, and when each syllable was said, which is [exact to 50 ms](../experiments/alignment/README.md) for 97% of the borders on clean speech. It expects the tones that people [really use](../experiments/spoken-tones/README.md), right for 98.6% of the syllables. It measures the [pitch](../experiments/pitch/README.md) of every syllable and shows it beside that of native speakers. Next come a reference voice, and models of our own.

**Next:** the first use of the page (05), then the reference voice (06), or 07 to begin with the models.

## Open plans

| Plan | Status | Depends on | Who writes | Needs the owner |
| --- | --- | --- | --- | --- |
| [05 · The practice page](05-practice-page.md) | In progress | – | Claude | **First use**, on the laptop |
| [06 · Reference voice](06-reference-voice.md) | Planned | 05 | Claude | Choose the voice, by ear |
| [07 · Test sets for judging](07-test-sets.md) | Planned | – | Claude | Record about 60 phrases |
| [08 · Tone classifier](08-tone-classifier.md) | Planned | 07 | **The owner writes the PyTorch** | The exercise |
| [09 · Pinyin model on Kaggle](09-pinyin-model.md) | Planned | 07, 08 | **The owner writes the PyTorch** | The exercise, and the Kaggle runs |
| [10 · Verdict and guidance](10-verdict-and-guidance.md) | Planned | 06, 08; better with 09 | Claude | A week of use |
| [11 · Phrases and progress](11-phrases-and-progress.md) | Planned | 05 | Claude | Choose phrases |
| [12 · Characters that the baseline does not know](12-unknown-characters.md) | Optional | –; better after 07 | Claude | – |
| [13 · Where the app runs](13-where-the-app-runs.md) | Planned | 05, 09 | Claude | Try it on phone and tablet, and choose |
| [14 · Difficult sounds](14-difficult-sounds.md) | Planned | 05, 06; better with 09 | Claude | Say which sounds are hard |

**Order.** The app (05, 06, 11) and the models (07, 08, 09) do not depend on each other and can alternate. 10 joins them. 14 helps with single sounds, and its first half needs no model. 13 brings the app to the phone, once 09 shows how big and how good our own model is. 12 is a stopgap until 09, only if it is needed.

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

- **A model made only for mispronunciations,** if the verdicts of Plan 10 are not good enough on OMPAL.
- **A native speaker's check** of phrases, reference recordings and verdicts.
- **A public write-up:** the model cards, the error rates, and what was learned.
- **Practising words from [Acervo](https://github.com/anton-dergunov/acervo-llm-dictionary).** It left scoring the learner's speech out on purpose, as a product of its own. This is that product.
- **Comparison with a paid service** on OMPAL.
