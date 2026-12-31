# Roadmap

Open work only. Each plan fits one focused session, or a few. A finished plan is deleted once everything lasting in it has moved to [`docs/`](../docs/design.md) or
[`experiments/`](../experiments/index.md). Git keeps the text, and numbers are not reused.

**Where things stand (30 December 2026):** the clean library replaced the prototype, and a practice page in the browser shows what it finds. `speech-coach analyze` says what was heard, how it differs from the target, and when each syllable was said, which is [exact to 50 ms](../experiments/alignment/README.md) for 97% of the borders on clean speech. It expects the tones that people [really use](../experiments/spoken-tones/README.md), right for 98.6% of the syllables. It measures the [pitch](../experiments/pitch/README.md) of every syllable and shows it beside that of native speakers. Eleven [reference voices](../experiments/reference-voice/README.md) can say any phrase, chosen by the owner's ear, and the page plays them and draws them beside the learner's curve. A [guide](../docs/design.md#the-guide-to-sounds-and-tones) inside the app explains every sound, tone and syllable, with words to hear and to try. How good a verdict is can be [measured](../experiments/test-sets/README.md) with one command: without any training we find 42% of learners' wrong tones where one teacher finds 57%, and what the page shows now is not yet a verdict. Next come phrases with recordings, and models of our own.

**Next:** the phrases and their recordings (11, parts A and B), because Google's credits end about the end of January 2027. 08 can begin meanwhile: the [test sets](../experiments/test-sets/README.md) are ready.

## Open plans

| Plan | Status | Depends on | Who writes | Needs the owner |
| --- | --- | --- | --- | --- |
| [08 · Tone classifier](08-tone-classifier.md) | **In progress:** the data is ready | – | **The owner writes the PyTorch** | The exercise |
| [09 · Pinyin model on Kaggle](09-pinyin-model.md) | Planned | 08 | **The owner writes the PyTorch** | The exercise, and the Kaggle runs |
| [10 · Verdict and guidance](10-verdict-and-guidance.md) | Planned | 08; better with 09 | Claude | A week of use |
| [11 · Phrases, and their recordings](11-phrases.md) | **In progress**, until the end of January 2027 | – | Claude | Start the slow run |
| [12 · Characters that the baseline does not know](12-unknown-characters.md) | Optional | – | Claude | – |
| [13 · Where the app runs](13-where-the-app-runs.md) | Planned | 09 | Claude | Try it on phone and tablet, and choose |
| [14 · Telling similar sounds apart](14-difficult-sounds.md) | Planned | –; better with 09 | Claude | Try the exercises |
| [16 · Progress, and what to practise next](16-progress.md) | Planned | –; better after 11 | Claude | A week of use |
| [17 · The owner's voice](17-the-owners-voice.md) | Planned | –; better after 08 and 11 | Claude | Record about 30 phrases |
| [18 · Own voice and reference equally loud](18-equal-loudness.md) | Planned | – | Claude | 15 minutes of listening |
| [19 · Check every Chinese text](19-check-the-texts.md) | Planned | – | Claude | At the end, for the open cases |
| [20 · Listen to the doubted recordings](20-check-the-recordings.md) | Waiting for a quiet time | 11 | Claude | Listening, in portions |

**Order.** The app (11, 14, 16) and the models (08, 09) do not depend on each other and can alternate, whenever there is time for one of them. 10 joins them. The guide in the app explains the sounds, 14 trains them, 11 has the phrases for it, and 16 says which ones to take. 17 checks the app on the owner's own voice and devices. 13 brings the app to the phone, once 09 shows how big and how good our own model is. 12 is a stopgap until 09, only if it is needed. 19 should come before the app is shown to others, and before many more phrases are written.

Statuses: `Planned`, `Next`, `In progress`, `Blocked`, `Waiting` (for a stated reason), `Optional`, `Later`.

## How to use these plans

1. Take a plan whose dependencies are done. Read the documents it names, and the code as it is now.
2. **Build for the target, not for today.** Nothing has to stay compatible. Remove what is replaced in the same change.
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
- **A native speaker's or teacher's check** of the guide's texts and its drawing of the tongue for zh ch sh r, of phrases, reference recordings and verdicts.
- **A public write-up:** the model cards, the error rates, and what was learned.
- **Practising words from [Acervo](https://github.com/anton-dergunov/acervo-llm-dictionary).** It left scoring the learner's speech out on purpose, as a product of its own. This is that product.
- **Comparison with a paid service** on OMPAL.
