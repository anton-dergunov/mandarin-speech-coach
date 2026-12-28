# Montreal Forced Aligner, for measuring

Says when each syllable and each sound was spoken, given the text. It checks our own alignment and is **not part of the app**: every start takes about 20 seconds.

```bash
docker build --platform linux/amd64 -t speech-coach-mfa:3.4.5 tools/mfa
uv run python tools/mfa/mfa.py recordings/ textgrids/
```

`recordings/` holds `<speaker>/<name>.wav` and beside it `<name>.txt` with the phrase in Chinese characters. The program adapts to each speaker, so the folders matter. All files go into one start: 850 sentences took about a minute on an Apple M1, where the image runs emulated.
From Python: `mfa.align(recordings, output)` and `mfa.read_textgrid(text)`.

## How it differs from plain MFA

- **One "word" per syllable.** MFA would cut the text into words, and a word outside its dictionary gets no times. We give it pinyin (`ni3 hao3`) and [`syllables.dict`](syllables.dict), all 412 syllables in five tones. So the readings are the same as in our library.
- **The same noise every time.** The model expects faint noise in a recording, and MFA adds random noise. We add it with a fixed seed instead, so two runs give the same files. Without any, perfect digital silence made MFA leave out a speaker silently.
- **A missing file is an error.**

`make_dictionary.py` wrote `syllables.dict` from MFA's own dictionary, and explains how.

## Good to know

- To MFA, some glides belong to the initial: `xʷ a n` for *huan*. *ri* is one single sound.
- 儿 counts as a syllable of its own, also in 哪儿.
- With Colima, Docker sees only the home folder. Files are therefore staged in the ignored `data/mfa/`.

## Licences

MFA is MIT. The acoustic model [`mandarin_mfa` 3.0.0](https://mfa-models.readthedocs.io/en/latest/acoustic/Mandarin/Mandarin%20MFA%20acoustic%20model%20v3_0_0.html) and the dictionary `mandarin_china_mfa` 3.0.0, from which `syllables.dict` is derived, are CC BY 4.0 (Michael McAuliffe and Morgan Sonderegger).
