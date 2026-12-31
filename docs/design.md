# Design

What this project is, how it is built, and why. The [roadmap](../plans/README.md) says what happens next; the
[experiment index](../experiments/index.md) holds the measured evidence.

**State on 29 December 2026:** the library says what was heard, how it differs from the expected syllables, when each one was said, and shows its pitch beside the usual one. The practice page records and shows all this in the browser. A reference voice says each phrase well, before and after an attempt, and its curve lies beside the learner's. How good a verdict is can be [measured](../experiments/test-sets/README.md), but the page gives none yet: verdict and our own models are still to come.

## The problem

A learner says a Mandarin phrase and wants to know: *how close was that, and what should I change?*

- A speech recognizer answers another question, whether the phrase could be guessed. Its language model repairs mistakes, so a wrong tone may pass ([more](judging.md#why-not-simply-use-speech-recognition)).
- A pitch curve alone leaves the reading to the learner, who compares it with the textbook shape of each tone. In a phrase that is often the wrong
  shape: a correct 我喜欢 begins with a *rising* 我, though the dictionary says third tone ([tones and pitch](tones-and-pitch.md)).

The app gives a phrase, records it, and shows what was heard beside what was expected, first in pinyin. Later it adds the curves, a verdict per
syllable, and how to make the sound that went wrong.

## Principles

1. **Evidence first, then a careful verdict.** Every verdict points at a syllable, a sound and a curve that the learner can hear and see.
2. **"Unsure" is an answer.** Experts agree only moderately on learners' tones ([numbers](models-and-data.md#how-well-experts-agree)). Calling correct speech wrong does
   more harm than missing a mistake.
3. **Measured in public.** How often the app is wrong is published, on speech of real learners judged by experts.
4. **Your voice stays with you.** Recordings never leave the learner's own computer. Only the text of a phrase goes to Google, and only if a Google voice is set up to say it.

## What is distinctive

Many of the features exist elsewhere: pitch curves, a verdict per syllable, tone changes, your own sentences ([similar projects](similar-projects.md)). What we
found nowhere together is that it is **open** (code, training, models), **measured** (published error rates on learners' speech), and **private**.
It is also a project for learning to build such models, and that is reason enough: being new is not a goal.

## Architecture

```text
┌──────────────────┐           ┌───────────────────────────────────────────────┐
│ web app          │ ────────► │ server      recordings in, one JSON result out │
│ record, show,    │ localhost │    │                                           │
│ play             │ ◄──────── │    ▼                                           │
└──────────────────┘           │ library     audio → sounds → alignment         │
                               │             tones, pitch, comparison, verdict  │
                               │    ▲                                           │
                               │ experiments and training use the same library │
                               └───────────────────────────────────────────────┘
```

**Where this runs for the learner is open:** wholly on the phone, or on the laptop with the phone as its screen. It was to be the laptop while an analysis took seconds. Now it takes a tenth of a second, and [our own model](#two-models-of-our-own) will have a third of the size. [Plan 13](../plans/13-where-the-app-runs.md) decides once that model exists. Until then the app is used on the laptop, and the web app knows the analysis only through one small interface, `Coach` in `web/src/coach.ts`, so that either way fits behind it.

| Layer | Does | Must not |
| --- | --- | --- |
| **Library** `mandarin_speech_coach` | Takes audio and a phrase, returns one typed result. Usable from Python and the command line | Know about HTTP, a browser or any interface; load a model on import |
| **Server** | Accepts recordings, calls the library, serves the web app. Holds the model, and keeps the phrases that a reference voice has said | Hold analysis logic |
| **Web app** | Records, draws, plays | Compute verdicts |
| **Experiments, training** | Import the library and measure it | Be imported by it |

**One result.** An `Analysis` holds the target syllables (character, dictionary tone, accepted tones as spoken and the reason), the heard syllables, how the two line up, the time of each
syllable, its pitch and the pitch to expect, and which model and version produced it. The command line, the server and the tests all use this one structure; the web app
gets it as JSON.

**A character that was heard as expected is always right,** and so is another character with the same sound: 事 for 是. Until there is a pinyin model, 儿 counts as a syllable of its own, so a correct
`nǎr` for 哪儿 may show a missing one.

**Tones are compared as spoken,** on both sides. A heard syllable has the wrong tone only if none of its tones is accepted for the target ([rules](tones-and-pitch.md#how-to-know-which-tones-are-expected)).

**One pass through one model.** The acoustic model runs once per recording. Its output gives what was heard, where each syllable is, and how sure the model is.

## The practice page

`speech-coach serve` starts the server on `localhost` only. The page is in `web/` (React, TypeScript, Vite).

- **One column per syllable:** how to say it, the curve over the usual shape, what was heard. Each row of a long phrase is a box, so that one sees what belongs together.
- **Every tone has its contour,** a small line that moves as the voice does, with its number. Colours alone have to be learned first, and some eyes mix up red and green.
- **Sound and tone are two answers.** Yellow on the letters means that another sound was heard, yellow on the contour another tone. It is the only colour that does not belong to a tone.
- **The side column** can be dragged wider or narrower on a laptop, also with the arrow keys. A double click gives the usual width. The browser remembers it.
- **Pinyin is written as dictionaries write it:** 妈妈 is `māma`, 你好 is `nǐ hǎo`. The contour shows the tone that is spoken, and an arrow leads to it only where it differs from the written one. The full tone of a neutral syllable is still accepted.
- **The details of a syllable are a table,** not sentences: sound and tone below each other, "say" and "heard" beside each other. It says "heard", never "wrong".
- **Echo cancelling, noise suppression and automatic gain are off.** They are made for calls, and can bend the pitch and cut quiet beginnings.
- **The recording ends** by hand, after two seconds of silence, or at 29 seconds. Silence is the lower half between the quietest and the loudest moment. Where speech stands out from the room by less than 12 decibels, only the hand stops it.
- **Listen first.** Before the first attempt ▶ plays the phrase in the reference voice, and a tap on a column its syllable. After an attempt a tap plays yours, then theirs. One syllable cut from speech sounds strange, so a switch takes the whole word.
- **The reference is a thin dark line** over the band and under your curve. Both are in semitones around each speaker's own median. A missing syllable shows the reference alone, an added one shows none. The overlay shows; it does not score.
- **A phrase goes to the reference voice only on a wish:** on ▶, on a tap, on record, or when an example is chosen. Never while typing, or half-typed phrases would go to Google. If no voice can speak, one can still practise, and only who wants to listen is told why.
- **Yours and theirs are joined to one sound** and played by one audio element. They are made equally loud, and then yours 4 decibels quieter. That was chosen by ear: at the same level, and still at 2 decibels less, the owner heard the own voice as the louder one, though a loudness meter does not. What is more than 12 decibels below the loudest moment counts as a pause: with a lower limit the noise of a room counted as speech, and made a noisy recording 5 decibels too loud. A phone allows one sound for each tap, and only an audio element can go slower (0.75×, 0.5×) without a lower voice.
- **An earlier attempt** is drawn on the pitch scale of the shown one, because each is measured around the median of its own voice.
- **The voice:** the server remembers the pitch of the attempts while it runs, and uses it from the fifth on. It takes them all for one speaker, so start it again when another person practises.
- **Speed:** 0.16 to 0.23 seconds from the end of the recording to the result, for a recording of 3.7 seconds on an M1 (29 December 2026). After some idle seconds the model's next pass can take a second, so pressing the button wakes it. Loading takes 6 seconds, and more on a busy machine; a recording made meanwhile waits.

## The guide to sounds and tones

A tap on a letter, a tone or a reason in the details opens the page that explains it. If `j` was heard for `q`, that page begins with the two compared. The book button opens the list of all pages. There is a page for each of the 21 first sounds, 39 endings (three of them written i), the five tones, the changes of tones, and each of the 411 syllables, which is put together from the pages of its two sounds. A table shows all syllables, and one page collects where the letters mislead.

- **As large as wanted:** beside the phrase, or over the whole page, where the text stands in two columns and the table of syllables fits. Then the keys of the practice page rest, because what they do could not be seen. Trying a word makes the guide small again.
- **For beginners first:** what to do, how to check it, what it is confused with, words to try. Phonetic letters, differences between speakers and sources are folded away under "More".
- **All texts and example words are in one file,** `web/src/guide/guide.json`. Tests hold its pinyin and tones to those of the library, every text needs a source, and every syllable must lead to its two sounds.
- **No phonetician and no teacher has checked the texts or the drawing.** They follow the sources that each page names.
- **The tongue for zh ch sh r is our own drawing.** The open drawing of such a sound shows the tip curled back, as in some other languages. In Mandarin it is only raised, to just behind the gum ridge ([Li, Chen & Xiong](https://doi.org/10.1017/S0025100317000287), after Lee & Zee). We drew it from such descriptions, not from an X-ray or a scan. The rest of the mouth, and the tongues for j q x, z c s and h, are from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Voiceless_alveolo-palatal_fricative_articulation.svg).
- **Single syllables are said by people,** in 54 recordings from Wikimedia Commons that the owner has listened to. 47 are from one collection and 7 from another with a higher voice, so we choose the voice only by choosing the file. The pages use the first collection where it has a fitting syllable. The page of credits names every author.
- **Example words are said by the reference voice,** when somebody listens. Where the owner heard that another voice says a word or a pair better, `guide.json` names it, or a recording of a person ([listening](../experiments/guide-words/README.md)). A named voice also says the word on the practice page. It speaks only while the voice is "Automatic". A pair always has one voice for both words, the chosen one too, because the owner judged the pairs as pairs.
- **Everything that can be heard says who speaks:** "Person" is a recording of somebody real, "AI" a synthetic voice. No synthetic voice says every single word well, so "AI 2" says the same in another one, to compare: Gemini 3.8 Vindemiatrix, or the default voice where another one is the first. Where that second voice failed the recognizer or the owner's ear, `guide.json` says so, and it is not offered. ▶ Reference on the practice page says "AI" too. "Not sure" beside it marks a [doubted recording](#the-reference-voice), in the guide once the word was heard. Who has chosen a voice on this computer has no "AI 2", because it would send the word to Google.

## The reference voice

`phrases.py` reads the collection of phrases to practise and computes what each one practises. `reference.py` has the table of voices, best first, and the store. [How they were chosen](../experiments/reference-voice/README.md).

- **The learner chooses** the voice in the page, for each browser. "Automatic" is the first of the table. If another voice speaks in its place, the page says so once, and asks Google again after a minute.
- **The default is Gemini 3.8 Charon, and Vindemiatrix comes second,** both chosen by the owner on 31 December 2026. Every phrase of the collection and every word of the guide is recorded by both, clearly and slowly ([how](../experiments/phrases/README.md)). The older voices stay in the list. Google retires Gemini 3.1, whose Charon was the default before, on 28 February 2027; what it recorded keeps playing.
- **A rejected recording is never played.** `data/recordings.json` names, for a phrase and a voice, who speaks instead, and `recordings.py` looks it up before the store is asked. Deleting the file would not do: Google would be asked again, and nobody would have checked the answer. If the voice was chosen by hand, a line under the phrase names the one that speaks.
- **A doubted recording is played, and says so:** "AI, not sure". Doubted means that Qwen or Whisper did not hear the phrase in it: 320 of about 6,500, most of them single syllables that only Whisper did not understand. The mark stays when the owner accepted the recording, because a beginner's ear is no proof. A recording without the mark is not proven either, and the settings say so.
- **A recording is made once** and kept in `data/references/`: Ogg Opus and a small JSON. It is found by what was sent to the voice, so another phrase, voice, pace or model is another recording. For a voice that is told our pinyin the tones count too. For one that reads the characters itself they do not, so a better tone rule does not throw away recordings that cost money.
- **Slow recordings are kept as voices of their own,** `gemini-3.8-charon-slow` and `gemini-3.8-vindemiatrix-slow`: the same speakers with another [direction](../experiments/slow-speech/README.md) and a pitch range of their own. They are recorded in advance and checked, and are not in the list of voices.
- **At 0.75× the slow recording plays,** as it is, where the speaking voice has one. It is never made on demand, so another phrase or voice is stretched as at 0.5×. The curve stays that of the clear recording, and yours and theirs one after the other are both stretched, because they are one sound.
- **The store is asked before the network.** What Google has said once still plays when there is no access to Google any more.
- **From Google to this computer, never the other way.** If Google cannot speak, the best local voice does, and the answer names it. It is stored under its own name, so Google is asked again next time. The same happens when Google's recording is silent, or far too short or too long for the phrase: Gemini once made a whole sentence of 老师. Who picks a local voice sends nothing.
- **One Google login, named by hand.** Google's own libraries take whichever login they find. Here account, project and login file are named in the environment and have to fit each other, before anything is sent.
- **Its pitch is measured around the voice's own fixed range,** known from 20 phrases or more, and never counted as the learner's.
- **The analysis of a recording is not stored.** It takes 0.1 to 0.2 seconds and would be outdated by every improvement.
- **Making one takes** 0.4 to 3 seconds with Google and 0.6 on an M1 here, after some seconds for loading. It has a worker of its own, so an attempt does not wait for it. Kokoro runs on the processor, because the graphics chip should not be used from two threads at once.

## Decisions

| Decision | Why |
| --- | --- |
| **A web app for laptop, tablet and phone** | Practice happens on all three, and it is one code base. Larger screens show more at once |
| **No Whisper** | It writes plausible text, which hides the mistakes we look for. A CTC model without a language model is more literal |
| **No Montreal Forced Aligner in the app** | Hard to install, and a new process for every phrase. It is [a tool in Docker](../tools/mfa/README.md) that checks our alignment |
| **`torchaudio.functional.forced_align`** | Ours to test, not to write: an own version in the prototype was wrong on known times, and its tests did not notice. This one was kept when torchaudio dropped most of its API |
| **Pauses are found in the sound,** not in the model's output | A long gap between two characters may be a slow syllable or a pause. Only silence tells ([how alignment works](models-and-data.md#how-ours-works)) |
| **Tones come from rules,** not from a model, and words from the longest match | 98.6% right, and every answer has a reason to show. `jieba` as a word splitter was [no better](../experiments/spoken-tones/README.md) |
| **PyAV** reads recordings | The decoders of ffmpeg without installing it, and from memory. A phone's MP4 can keep its index at the end, which a pipe into the `ffmpeg` program cannot read |
| **SwiftF0** extracts the pitch | [Better than Praat](../experiments/pitch/README.md) on our tests, tiny, and MIT, while Praat is GPL 3. Praat stays a tool for comparing |
| **Expected shapes are measured,** not drawn | Averages of 40 native speakers, for each tone between its neighbours ([why](tones-and-pitch.md#the-shape-to-expect)) |
| **Semitones around the speaker's median**, not Hertz | Comparable between a low and a high voice, and between two attempts |
| **Two small models of our own** | See below |
| **No compatibility with the prototype** | Nobody uses it |

### Two models of our own

1. **Tone classifier.** Small, from the pitch curve of a syllable and its neighbours. In [OMPAL](models-and-data.md#speech-of-learners) learners get 13% of tones wrong, but under 2% of
   consonants and of vowels, so tones come first. What it sees is made in one place, `features.py`, for training, tests and the app. The [data](../experiments/tone-classifier/README.md) is ready, the model is not.
2. **Pinyin model.** A Chinese wav2vec2 or HuBERT of base size, fine-tuned to write initials and tonal finals instead of characters. A character hides the sound: 是 and 事 are the
   same syllable, and a wrong tone turns into another plausible character.

A third model, made only to find mispronunciations, comes if these two are not good enough on learners' speech.

## Left out

- Open conversation, a course by HSK level, points and streaks. This is an instrument for short phrases.
- Streaming analysis. A tone cannot be judged before its syllable ends, so analysing a finished recording quickly is enough. The target is under a second for a phrase of ten seconds.
- An aligner of our own for its own sake. The pinyin model gives alignment as a by-product.
