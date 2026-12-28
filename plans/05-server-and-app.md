# Plan 05: Server and phone app

**Status:** Planned. **Depends on:** nothing open. **Needs the owner:** yes, the first real use, on the phone.

Two sessions: the server with a plain page that records, then the design.

## Outcome

On the phone or the desktop: type or pick a phrase, press record, speak, and see within about a second what was heard beside the target. The laptop does the work and is idle otherwise.

## The first view

1. **Target:** each character with its syllable, coloured by the tone as spoken, and a small mark where that differs from the dictionary ("3→2"; tap for the reason).
2. **Heard:** the same line in pinyin, with differences marked. **Pinyin first, characters small:** the sound is what matters.
3. **Your recording,** playable, as a whole and by tapping a syllable.
4. **Below, folded on a phone:** your pitch over the expected shape, syllable by syllable.

No verdict yet. The page says "heard", never "wrong", until [Plan 10](10-verdict-and-guidance.md) has numbers to support it.

## Steps

- [ ] **Server** in `src/mandarin_speech_coach/server/`, FastAPI, installed as an extra. `POST /api/analyses` takes a recording and a phrase and returns the `Analysis`; `GET /api/health`. One analysis at a time. The model loads on the first request, with a visible "getting ready", and is freed after 10 minutes without use.
- [ ] **Reachable** only on `127.0.0.1`, and through `tailscale serve` from the owner's devices over HTTPS. Document the two commands. Turning on Tailscale's certificates makes the machine's name public in certificate logs.
- [ ] **Start** by one command. Starting at login is an option for later.
- [ ] **Web app** in `web/`: React, TypeScript, Vite, `vite-plugin-pwa`, vitest, as in Acervo. Take over `pinyin.ts` and its test vectors, the syllable columns and contours of `Reading.tsx`, the `--tone-*` colours, and the letters-and-marks font.
- [ ] **Recording:** switch off echo cancelling, noise suppression and automatic gain, which can bend pitch and cut quiet starts. Show the level. Stop by hand, and after two seconds of silence. Handle: no permission, no microphone, laptop asleep, a call that interrupts.
- [ ] **Keep** the owner's recordings on the laptop, in the ignored `data/recordings/`, with phrase and result, **switched on by the owner**. They are the best test material that [Plan 07](07-test-sets.md) can get. Deleting one is one tap.
- [ ] **Remember the voice.** One short phrase says little about it, so measure it on all kept recordings (`measure_voice`) and give it to `analyze` ([why](../docs/tones-and-pitch.md#measuring-pitch)).
- [ ] **Design** with two or three variants of the first view on a real phone before building one of them in full.

## Tests

- Server: a stored recording in, a stored result out (model replaced by stored log-probabilities); broken file; empty recording; two requests at once.
- Web: the difference view from stored results, among them nothing heard, one syllable too many, a phrase of 15 characters.
- By hand, with a list: Safari on an iPhone or iPad, Chrome on Android, desktop; in the browser and installed. Safari's microphone in installed apps has broken before.

## Done when

The owner has practised ten phrases on the phone and says what is confusing; those notes are worked into the plans. An answer to a phrase of three seconds takes under one second after the first one, measured on the laptop.
