# Plan 05: The practice page

**Status:** In progress. **Depends on:** nothing open. **Needs the owner:** yes, to choose the design, and for the first real use.

Everything is built. What is left is the owner's first real use.

## Outcome

At `localhost` on the laptop: type or pick a phrase, press one button, speak, and see within about a second what was heard beside the target. Then look closer at one syllable, and try again.

The page suits a laptop, a tablet and a phone from the start, though for now it is used on the laptop. **Where the app runs in the end is open,** and [Plan 13](13-where-the-app-runs.md) decides it. So the page knows the analysis only through one small interface, and the server is its only implementation for now:

```ts
interface Coach {
  status(): Promise<"loading" | "ready" | "failed">;
  wake(): void;
  describe(phrase: string): Promise<ExpectedSyllable[]>;
  analyze(recording: Blob, phrase: string): Promise<Analysis>;
}
```

Nothing else is built for that future.

## The page

- **The loop:** phrase, one big button, heard beside target, again. Trying again takes one tap, or the space bar.
- **Target:** each character with its syllable, coloured by the tone as spoken, and a small mark where that differs from the dictionary ("3→2").
- **Heard:** the same line in pinyin, with differences marked. **Pinyin first, characters small:** the sound is what matters.
- **From overview to cause:** a tap on a syllable shows the expected and the heard sound, why the tone is said so, its curve over the usual shape, and plays just that syllable.
- **Sound and tone are two answers.** A wrong consonant or vowel counts as much as a wrong tone, and the details say each apart. The present model notices only some wrong sounds: in 今天天气很好 it heard j and x in place of q, but not c.
- **Attempts** at this phrase stay on the page until it is closed, so that one hears and sees whether a change helped.
- **"Heard", never "wrong",** until [Plan 10](10-verdict-and-guidance.md) has numbers to support it. The present model is unreliable for tones, so the curve and the playback stand beside its answer. A missing curve gives its reason.

| Screen | Layout |
| --- | --- |
| Phone | One column, the button in reach of the thumb, details in a sheet from below, long phrases wrap |
| Tablet | Larger, all curves shown, details at the side when held sideways |
| Laptop | Phrase and curves wide, details and attempts at the side, keys for recording, replay and moving between syllables |

## Steps

- [x] **Stored results** in `tests/data/analyses/`, from artificial and sample recordings: as spoken, with differences, nothing heard, one syllable too many, 15 characters. Shared by the Python tests, the web tests and the design variants. Later they check any port of the analysis.
- [x] **Design:** three variants with these results, at all three sizes, light and dark. **The owner chose "Columns"** on 29 December 2026: one column per syllable, with target, curve and heard sound below each other. From the owner's notes: every row of a long phrase is a box of its own, so that one sees what belongs together, and a mark such as "missing" must fit into its column on a phone.
- [x] **Server** in `server.py`, FastAPI, installed as an extra, started by `speech-coach serve`, only on `127.0.0.1`. `GET /api/health`; `GET /api/phrases`, the target before recording, or why it cannot be used; `POST /api/analyses`, a recording and a phrase in, the `Analysis` out. The model loads at the start, in the background, with a first pass to warm up. One analysis at a time.
- [x] **The voice,** without storing anything: the pitch tracks of the attempts stay in memory while the server runs, and from the fifth on `analyze` gets the voice measured on them ([why](../docs/tones-and-pitch.md#measuring-pitch)).
- [x] **Web app** in `web/`: React, TypeScript, Vite, vitest, as in Acervo. Take over the placing of tone marks with its test vectors, the syllable columns and contours, the `--tone-*` colours and IBM Plex.
- [x] **Recording:** switch off echo cancelling, noise suppression and automatic gain, which can bend pitch and cut quiet starts. "Speak now" only when the recorder really runs. Show the level. Stop by hand, after two seconds of silence, or at 29 seconds. Say it clearly when there is no permission, no microphone, an interruption, or no answer, and offer to send the same recording again.
- [ ] **First use:** the owner practises ten phrases on the laptop with a real microphone. Watch above all: does it stop at the right moment, in a quiet and in a noisy room? Is it clear what to change next?

## Tests

- Server: a recording in, the stored result out (model replaced by stored log-probabilities); broken file; empty recording; two requests at once; a request while the model loads; the voice from the fifth attempt on.
- Web: the stored results as shown; the end of speech in quiet and in noise; every message; sending again.
- By hand: Chrome on the laptop, and the page at the three sizes, light and dark.

## Done when

The owner has practised ten phrases on the laptop and says what is confusing; those notes are worked into the plans. An answer to a phrase of three seconds takes under one second, measured on the laptop: [0.16 to 0.23 seconds](../docs/design.md#the-practice-page).
