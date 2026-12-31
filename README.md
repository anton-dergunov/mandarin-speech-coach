# Mandarin Speech Coach

[![CI](https://github.com/anton-dergunov/mandarin-speech-coach/actions/workflows/ci.yml/badge.svg)](https://github.com/anton-dergunov/mandarin-speech-coach/actions/workflows/ci.yml)

Say a Mandarin phrase and see how close it was, syllable by syllable. Everything runs on your own computer.

A speech recognizer guesses the phrase from its context and so repairs your mistakes. This project listens more literally: it writes down the sounds, compares them in pinyin with what you wanted to say, tells when each syllable was said, and draws its pitch beside that of native speakers.

**State:** a practice page for the browser, a command, and the Python library behind both. It uses a ready-made speech model that writes characters, so it hears wrong sounds roughly and wrong tones unreliably. A [reference voice](#reference-voices) says each phrase well, to listen to and to compare with. Next come many phrases to practise, and models trained for this task with published error rates: see the [roadmap](plans/README.md).

## Install

You need [uv](https://docs.astral.sh/uv/). It fetches Python and everything else.

```bash
git clone https://github.com/anton-dergunov/mandarin-speech-coach
cd mandarin-speech-coach
uv sync
```

The first analysis downloads the speech model (1.2 GB).

## The practice page

It also needs [Node.js](https://nodejs.org/) 22 or newer, to build the page once.

```bash
uv sync --extra server
npm --prefix web ci
npm --prefix web run build
uv run speech-coach serve
```

Then open <http://localhost:8530>, press the button or the space bar, and say the phrase. To hear it first, install the [reference voices](#reference-voices). The recording stops by itself when you do.

![The practice page after an attempt at 今天天气很好](docs/assets/practice-page.png)

- **Above:** how to say it, with the tones that speakers really use, each drawn as a small line that moves as the voice does. Two lines with an arrow mean that the dictionary has another tone.
- **In the middle:** your pitch over the shape that is usual for native speakers. The thin dark line is the reference voice.
- **Below:** what was heard. Yellow marks what differs: letters for a consonant or a vowel, the small line for the tone.
- **A tap on a syllable** plays yours and then the reference, and compares its sound and its tone with what was heard. Before the first attempt it plays the reference alone.
- **How to make it:** a tap on a letter, a tone or a reason in the details explains that sound: what tongue, lips and air do, how to check it, what it is easily confused with, and words to try. The book at the top opens the whole guide, with all 411 syllables; a button there gives it the whole page. No teacher has checked its texts yet; they name their sources.
- **Slower:** 1×, 0.75× or 0.5×, without changing the pitch. At 0.75× the phrases of the collection are really spoken slowly.
- **Keys:** `Space` records, `P` plays you, `R` the reference, with `Shift` only the chosen syllable or word. `S` changes the speed, `←` and `→` go from syllable to syllable.

Here a synthetic voice said `hào` for `hǎo` on purpose, and the page noticed. It does not notice everything, and it can be wrong about correct speech. Your recordings stay in the open page and in the memory of the server; they are never written to disk or sent anywhere.

## Reference voices

The page can say every phrase well, in eleven voices. The loudspeaker at the top chooses one.

```bash
uv sync --extra server --extra voice    # Python 3.12, for the voices on this computer
```

- **Three voices run on this computer** ([Kokoro](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh), 330 MB, downloaded once) and send nothing.
- **Eight are Google's,** among them the one that [won a blind listening](experiments/reference-voice/README.md). They get **the text of the phrase**, never a recording. A phrase is sent when you play it, record it or choose it as an example, never while you type. Without a login a local voice speaks, and the page says so.
- **Every phrase is made once** and kept in `data/references/`, about 22 KB each.

Google's voices need a Google Cloud project with the Text-to-Speech API, and for Gemini 3.8 the Agent Platform API, which may cost money, and three variables, for example in an ignored `.env` that `uv run --env-file .env speech-coach serve` reads:

```bash
SPEECH_COACH_GOOGLE_ACCOUNT=you@example.com
SPEECH_COACH_GOOGLE_PROJECT=your-project
GOOGLE_APPLICATION_CREDENTIALS=/path/to/the/login.json
```

The file is what `gcloud auth application-default login` writes, with this project as its quota project. Nothing is sent unless the file belongs to exactly this account and project.

## The command

```bash
uv run speech-coach analyze samples/exhibition-hall.wav 展览馆
```

```text
target   said as                       heard    seconds    sure
展 zhǎn  3→2 or 3, third before third  展 zhǎn  0.39–0.59  58%
览 lǎn   3→2, third before third       览 lǎn   0.59–0.84  76%
馆 guǎn                                官 guān  0.84–1.18  2%    tone
```

- **target** and **heard**: what should have been said, and what the model wrote down without knowing the target.
- **said as**: the tones that speakers really use, where they are not the dictionary's, and why. They are [right for 98.6% of the syllables](experiments/spoken-tones/README.md) of one professional speaker. `--tones 223` states them by hand.
- **seconds**: where the syllable is in the recording.
- **sure**: how strongly the model hears this very character there.
- The last column names what differs: `initial`, `final`, `tone`, `missing` or `added`.

This recording is a synthetic voice that says the phrase well, so the difference is **the model's mistake, not the speaker's**. That is why the output says "heard" and not "wrong".

**Pitch:** `--plot picture.png` draws every syllable over the shape that its tone usually has between these neighbours, averaged over 40 native speakers. It needs `uv sync --extra plot`.

![The pitch of 我喜欢机器学习, syllable by syllable](docs/assets/pitch-per-syllable.png)

A curve outside the band is not a mistake: voices differ, and the full third tone at the end of a phrase is as right as the low one that is drawn.

`--json` prints the whole result. From Python:

```python
from mandarin_speech_coach import analyze

analysis = analyze("samples/thanks.wav", "谢谢")
```

Recordings may be WAV, MP3, WebM, MP4, Ogg or FLAC, up to 30 seconds. Phrases must be in simplified Chinese characters, numbers included. The model does not know some everyday characters, such as 碗 and 啤, and says so.

## Read more

[Design](docs/design.md) · [Tones and pitch](docs/tones-and-pitch.md) · [How a tone is judged](docs/judging.md) · [Models and data](docs/models-and-data.md) · [Similar projects](docs/similar-projects.md) · [Roadmap](plans/README.md)

## Development

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run pytest -m slow   # with the real model, on the sample recordings
npm --prefix web test   # the page; `npm --prefix web run dev` shows changes at once, beside `speech-coach serve`
```

## License

[MIT](LICENSE). The speech model, the Kokoro voices and the [samples](samples/README.md) are under Apache 2.0. The optional extra `voice` also installs `phonemizer`, which Kokoro's package asks for and which is under GPL 3. The word lists in [`data/`](src/mandarin_speech_coach/data/LICENSE.txt) come from [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) and are under CC BY-SA 4.0. The pitch shapes there are averages of [AISHELL-3](https://www.openslr.org/93), under Apache 2.0. The recordings and drawings of the guide come from Wikimedia Commons under [their own licences](web/src/guide/LICENSE.txt). The page uses [IBM Plex Sans](https://github.com/IBM/plex) under the SIL Open Font License.
