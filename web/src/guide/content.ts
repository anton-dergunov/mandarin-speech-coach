/** What the guide knows. `guide.json` is written by hand and checked by `tests/test_guide.py`. */

import type { SpokenSyllable, Tone } from "../analysis";
import data from "./guide.json";

export interface Word {
  /** The syllables of the dictionary: `ni3 hao3`. */
  pinyin: string;
  /** As they are said, if that differs: `ni2 hao3`. */
  spoken?: string;
  meaning: string;
}

export interface Sound {
  ipa: string;
  name: string;
  /** Said by a person. A key of `recordings`. */
  recording: string;
  mouth?: "down" | "up";
  /** The drawing shows the hiss, but the sound begins with a stop. */
  closes?: boolean;
  do: string[];
  check: string;
  spelling?: string;
  words: string[];
  more: string[];
  sources: string[];
}

export interface ToneText {
  name: string;
  recording: string;
  do: string;
  trap: string;
  words: string[];
  more: string[];
  /** The rule that changes this tone. */
  leads?: string;
  reasons?: string[];
  sources: string[];
}

export interface Rule {
  title: string;
  text: string[];
  words: string[];
  /** Those of the library that this rule explains. */
  reasons: string[];
  sources: string[];
}

/** Two words that differ in one part only. */
export interface Pair {
  part: "initial" | "final" | "tone";
  between: [string, string];
  words: [string, string];
  tell: string;
}

export interface Recording {
  file: string;
  author: string;
  licence: string;
  licenceUrl: string;
  page: string;
}

interface Content {
  words: Record<string, Word>;
  initials: Record<string, Sound>;
  finals: Record<string, Sound>;
  tones: Record<string, ToneText>;
  rules: Record<string, Rule>;
  pairs: Pair[];
  sources: Record<string, { title: string; url: string }>;
  recordings: Record<string, Recording>;
}

export const GUIDE = data as unknown as Content;

export type Page =
  | { at: "start" }
  | { at: "credits" }
  | { at: "rule"; id: string }
  /** `beside`: the other sound of a mistake, said or heard. The comparison with it comes first. */
  | { at: "initial" | "final" | "tone"; id: string; beside?: string };

const TEXTS = { initial: GUIDE.initials, final: GUIDE.finals, tone: GUIDE.tones };

/** The page of a part of a syllable, if there is one: 嗯 has a sound outside the table. */
export function pageOf(
  part: Pair["part"], said: SpokenSyllable, heard?: SpokenSyllable | null,
): Page | undefined {
  const id = idOf(part, said);
  const beside = heard ? idOf(part, heard) : undefined;
  return hasPage(part, id) ? { at: part, id, ...(beside !== id && { beside }) } : undefined;
}

function idOf(part: Pair["part"], syllable: SpokenSyllable): string {
  if (part === "tone") return String(syllable.spoken[0]);
  if (part === "initial") return syllable.initial;
  if (syllable.final !== "i") return syllable.final;
  // One letter for three sounds.
  if (["zh", "ch", "sh", "r"].includes(syllable.initial)) return "i-zh";
  return ["z", "c", "s"].includes(syllable.initial) ? "i-z" : "i";
}

/** Where a reason of the library is explained. */
export function pageAbout(reason: string): Page | undefined {
  const [rule] = Object.entries(GUIDE.rules).find(([, one]) => one.reasons.includes(reason)) ?? [];
  if (rule) return { at: "rule", id: rule };
  const [tone] = Object.entries(GUIDE.tones).find(([, one]) => one.reasons?.includes(reason)) ?? [];
  return tone ? { at: "tone", id: tone } : undefined;
}

export interface Comparison {
  other: string;
  /** The one of this page first. */
  words: [string, string];
  tell: string;
}

export const hasPage = (part: Pair["part"], id: string): boolean => id in TEXTS[part];

export function comparisons(part: Pair["part"], id: string): Comparison[] {
  return GUIDE.pairs
    .filter((one) => one.part === part && one.between.includes(id))
    .map(({ between, words, tell }): Comparison => between[0] === id
      ? { other: between[1], words, tell }
      : { other: between[0], words: [words[1], words[0]], tell });
}

/** Every syllable of a word, with the tone that is said. */
export function syllablesOf(text: string): { character: string; pinyin: string; tone: Tone }[] {
  const { pinyin, spoken = pinyin } = GUIDE.words[text]!;
  const said = spoken.split(" ");
  return pinyin.split(" ").map((one, at) => ({
    character: [...text][at]!, pinyin: one, tone: Number(said[at]!.at(-1)) as Tone,
  }));
}

const FILES = import.meta.glob<string>("./recordings/*.ogg", {
  eager: true, query: "?url", import: "default",
});
const fetched = new Map<string, Promise<Blob>>();

export function recordingOf(key: string): Promise<Blob> {
  let sound = fetched.get(key);
  if (!sound) {
    sound = fetch(FILES[`./recordings/${GUIDE.recordings[key]!.file}`]!).then((answer) => {
      if (!answer.ok) throw new Error("This recording could not be loaded.");
      return answer.blob();
    });
    fetched.set(key, sound);
    sound.catch(() => fetched.delete(key));
  }
  return sound;
}
