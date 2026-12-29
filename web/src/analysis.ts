/** What the library returns, as `analysis.py` and its neighbours define it. The page adds nothing. */

export type Tone = 1 | 2 | 3 | 4 | 5;
export type Part = "initial" | "final" | "tone";

export interface SpokenSyllable {
  character: string;
  /** With the tone as a digit, 5 for neutral: `xi3`, `lü4`. */
  pinyin: string;
  initial: string;
  /** In full spelling: `iou` in both `you` and `liu`. */
  final: string;
  /** Of the character by itself. */
  tone: Tone;
  /** The accepted tones, the usual one first. */
  spoken: Tone[];
  /** Why `spoken` is not simply the dictionary's tone. */
  reason: string | null;
  /** As dictionaries write it in this word: `ma5` in 妈妈, where `pinyin` has the full tone. */
  written: string;
}

export interface Shape {
  points: number[];
  spread: number[];
}

/** A syllable of the phrase. */
export interface PhraseSyllable extends SpokenSyllable {
  break_after: boolean;
  /** Syllables of one word share this number. */
  word: number;
}

export interface ExpectedSyllable extends PhraseSyllable {
  expected: Shape;
}

/** Semitones above the speaker's median; null where the voice breaks off. */
export type Points = (number | null)[];

export interface TargetSyllable extends PhraseSyllable {
  start: number;
  end: number;
  confidence: number;
  melody: {
    said: { start: number; end: number; points: Points | null; reason: string | null };
    tone: Tone;
    expected: Shape;
    distance: { height: number; shape: number } | null;
  };
}

export interface Pair {
  target: number | null;
  heard: number | null;
  wrong: Part[];
}

export interface Analysis {
  phrase: string;
  target: TargetSyllable[];
  heard: SpokenSyllable[];
  pairs: Pair[];
  pitch: {
    times: number[];
    hertz: number[];
    confidence: number[];
    semitones: Points;
    voice: { median: number; lowest: number; highest: number } | null;
    voice_known_before: boolean;
  };
  duration: number;
  model: { name: string; revision: string };
}
