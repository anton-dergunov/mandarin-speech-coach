# Experiment index

Small, reproducible investigations that decide something. One directory each, with a report, the scripts and the results.

| Experiment | Date | Status | Main finding |
| --- | --- | --- | --- |
| [Alignment](alignment/README.md) | 28 December 2026 | Complete | Ours stays: 97.2% of syllable borders within 50 ms of hand-checked times. On learners it agrees with the Montreal aligner on 67% only |
| [Tones as spoken](spoken-tones/README.md) | 28 December 2026 | Complete | Our rules accept the tone that was said for 98.6% of syllables; `pypinyin` alone 91.9%. "Neutral" syllables are said in full about half the time |
| [Pitch](pitch/README.md) | 28 December 2026 | Complete | SwiftF0 extracts the pitch better than Praat. The nearest average shape names the labelled tone for 61.9% of a studio speaker's syllables: the baseline for the classifier |
| [Reference voice](reference-voice/README.md) | 29 December 2026 | Voices chosen | In a blind listening Google's Gemini Kore wins, but Gemini Charon is the default since it [makes fewer mistakes](phrases/README.md); the best local voice is Kokoro `zm_052`. Told our pinyin, voices say it: 198 of 200 readings right, but Chirp 3 then adds syllables. Our check cannot hear another reading of the same character |
| [Test sets](test-sets/README.md) | 29 December 2026 | Complete | One command scores any verdict. Without training we find 42% of learners' wrong tones where one teacher finds 57%. What the page shows now blames over 20% of native tones at normal speed |
| [Words of the guide](guide-words/README.md) | 30 December 2026 | Complete | Gemini Kore, best for phrases, is the weakest of Google's voices for single words: 63 of 83 heard as written, Gemini 3.1 Charon 76. The guide names another voice where the owner heard a better one |
| [Recording the phrases](phrases/README.md) | 30 December 2026 | Recorded and marked, listening open | 3,244 of 3,267 phrases have a good recording in both Gemini voices, for $5.37. Kore needs a second take for 30% of single syllables, but for 2% of phrases. Whisper judges short words well only when several are joined into one clip |
| [Slow recordings](slow-speech/README.md) | 30 December 2026 | Complete: all phrases are to be recorded slowly by Gemini 3.8 | Asked to speak slowly, Gemini takes 1.6 to 3.3 times as long and puts pauses between the words, while 0.75× is 1.33 times. The owner likes it, above all in longer phrases, but its lead over stretching is smaller than the owner's marks vary. Kore of 2.5 says short words twice, no voice of the newer models does |
| [Tone classifier](tone-classifier/README.md) | 30 December 2026 | Data ready, no model yet | 84,735 syllables of 60 speakers. On voices not heard before, the nearest average shape names 51.6% of the tones, and always guessing the fourth tone 34.6% |

## A report says

- **the decision** first, in a sentence or two, then the numbers behind it;
- the question, and the rule for deciding, **written before the results were seen**;
- data, sample, model versions, settings, machine, and the size of every group behind a percentage;
- good, typical and bad examples, not only averages;
- what was not checked, and what may be wrong;
- the commands to repeat it.

## What is committed

- Scripts, configuration, labels, scores and results of up to a few MB, if the licence allows it and nothing private is inside.
- **Not** recordings, model files or caches. They go to the ignored `data/` directory.
- Recordings of real people, the owner's included, are never committed. Numbers from them may be.
