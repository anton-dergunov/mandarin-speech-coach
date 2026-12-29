import type { SpokenSyllable, Tone } from "./analysis";

const MARKS: Record<string, string> = {
  a: "āáǎà", e: "ēéěè", i: "īíǐì", o: "ōóǒò", u: "ūúǔù", ü: "ǖǘǚǜ",
};

/** `xi3` → `xǐ`: on `a` or `e`, on the `o` of `ou`, else on the last vowel. From Acervo. */
export function withToneMark(pinyin: string): string {
  const parts = /^(.+)([1-5])$/.exec(pinyin);
  if (!parts) return pinyin;
  const letters = parts[1]!;
  const tone = Number(parts[2]);
  if (tone === 5) return letters;
  const first = ["a", "e", "ou"].map((one) => letters.indexOf(one)).find((at) => at >= 0);
  const at = first ?? [...letters].findLastIndex((letter) => letter in MARKS);
  if (at < 0) return letters;
  return letters.slice(0, at) + MARKS[letters[at]!]![tone - 1] + letters.slice(at + 1);
}

/** The written syllable in two parts: `qì` → `q`, `ì`. The first is empty for `ān` or `wǒ`. */
export function parts(syllable: SpokenSyllable): [string, string] {
  const text = withToneMark(syllable.written);
  const length = syllable.pinyin.startsWith(syllable.initial) ? syllable.initial.length : 0;
  return [text.slice(0, length), text.slice(length)];
}

export const usualTone = (syllable: SpokenSyllable): Tone => syllable.spoken[0]!;

export const writtenTone = (syllable: SpokenSyllable): Tone => Number(syllable.written.at(-1)) as Tone;

export const toneName = (tone: Tone): string => (tone === 5 ? "neutral tone" : `tone ${tone}`);

export const HOW_IT_SOUNDS: Record<Tone, string> = {
  1: "high and level",
  2: "rises",
  3: "low, may rise at the end",
  4: "falls steeply",
  5: "short and light",
};
