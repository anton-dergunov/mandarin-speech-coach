# Mandarin Speech Coach

[![CI](https://github.com/anton-dergunov/mandarin-speech-coach/actions/workflows/ci.yml/badge.svg)](https://github.com/anton-dergunov/mandarin-speech-coach/actions/workflows/ci.yml)

Say a Mandarin phrase and see how close it was, syllable by syllable. Everything runs on your own computer.

A speech recognizer guesses the phrase from its context and so repairs your mistakes. This project listens more literally: it writes down the sounds, compares them in pinyin with what you wanted to say, tells when each syllable was said, and draws its pitch beside that of native speakers.

**State:** a Python library and one command. It uses a ready-made speech model that writes characters, so it hears wrong sounds roughly and wrong tones unreliably. Next come a phone app, and models trained for this task with published error rates: see the [roadmap](plans/README.md).

## Install

You need [uv](https://docs.astral.sh/uv/). It fetches Python and everything else.

```bash
git clone https://github.com/anton-dergunov/mandarin-speech-coach
cd mandarin-speech-coach
uv sync
```

The first analysis downloads the speech model (1.2 GB).

## Example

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

[Design](docs/design.md) · [Tones and pitch](docs/tones-and-pitch.md) · [Models and data](docs/models-and-data.md) · [Similar projects](docs/similar-projects.md) · [Roadmap](plans/README.md)

## Development

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run pytest -m slow   # with the real model, on the sample recordings
```

## License

[MIT](LICENSE). The speech model and the [samples](samples/README.md) are under Apache 2.0. The word lists in [`data/`](src/mandarin_speech_coach/data/LICENSE.txt) come from [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) and are under CC BY-SA 4.0. The pitch shapes there are averages of [AISHELL-3](https://www.openslr.org/93), under Apache 2.0.
