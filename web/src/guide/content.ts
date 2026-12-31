/** What the guide knows. `guide.json` is written by hand and checked by `tests/test_guide.py`. */

import type { SpokenSyllable, Tone } from "../analysis";
import data from "./guide.json";
import { parts } from "./syllables.json";

export interface Word {
  /** The syllables of the dictionary: `ni3 hao3`. */
  pinyin: string;
  /** As they are said, if that differs: `ni2 hao3`. */
  spoken?: string;
  meaning: string;
  /** Says it better than the first of the voices does. Chosen by ear, word by word. */
  voice?: string;
  /** A person says it better still. A key of `recordings`. */
  recording?: string;
  /** The other voice to compare with failed the check or the owner's ear, so it is not offered. */
  second?: false;
}

/** Where the drawing puts the tongue. */
export type Tongue = "down" | "up" | "teeth" | "back";

export interface Sound {
  ipa: string;
  name: string;
  /** Said by a person. A key of `recordings`. */
  recording?: string;
  /** How learners know it, if that is not the full spelling: `iu` for `iou`. */
  letters?: string;
  /** Unlike anything in English. */
  hard?: boolean;
  mouth?: Tongue;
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
  recording?: string;
  /** Those of the library that this rule explains. */
  reasons: string[];
  sources: string[];
}

/** Two words that differ in one part only. */
export interface Pair {
  part: "initial" | "final" | "tone";
  between: [string, string];
  words: [string, string];
  /** Makes the difference clearer than the first of the voices does. */
  voice?: string;
  /** As for a word. */
  second?: false;
  tell: string;
}

/** Where the letters mislead, and the pages that say more. */
export interface Trap {
  title: string;
  text: string;
  about: ["initial" | "final", string][];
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
  spelling: Trap[];
  pairs: Pair[];
  sources: Record<string, { title: string; url: string }>;
  recordings: Record<string, Recording>;
}

export const GUIDE = data as unknown as Content;

export type Page =
  | { at: "start" }
  | { at: "credits" }
  | { at: "table" }
  | { at: "spelling" }
  /** Without its tone: `qu`. */
  | { at: "syllable"; id: string }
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
  return idOfFinal(syllable.initial, syllable.final);
}

/** One letter i for three sounds. */
function idOfFinal(initial: string, final: string): string {
  if (final !== "i") return final;
  if (["zh", "ch", "sh", "r"].includes(initial)) return "i-zh";
  return ["z", "c", "s"].includes(initial) ? "i-z" : "i";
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
  voice?: string;
  second?: false;
  tell: string;
}

/** Who says it best, if that is not the first of the voices. */
export const voiceOf = (phrase: string): string | null => GUIDE.words[phrase]?.voice ?? null;

/** To compare with the first of the voices, because none says every single word well. */
export const SECOND_VOICE = "gemini-3.8-vindemiatrix";

export const hasPage = (part: Pair["part"], id: string): boolean => id in TEXTS[part];

export function comparisons(part: Pair["part"], id: string): Comparison[] {
  return GUIDE.pairs
    .filter((one) => one.part === part && one.between.includes(id))
    .map(({ between, words, voice, second, tell }): Comparison => between[0] === id
      ? { other: between[1], words, voice, second, tell }
      : { other: between[0], words: [words[1], words[0]], voice, second, tell });
}

/** Every syllable of Mandarin without its tone: how it is written, its initial and its final. */
export const SYLLABLES = new Map(parts.map(([written, initial, final]) =>
  [written!, { written: written!, initial: initial!, final: idOfFinal(initial!, final!) }]));

/** The guide's words that contain it, short ones first. */
export const wordsWith = (syllable: string): string[] =>
  Object.keys(GUIDE.words)
    .filter((word) => syllablesOf(word).some((one) => one.pinyin.slice(0, -1) === syllable))
    .sort((one, other) => one.length - other.length);

/** Of this syllable in any tone. */
export const recordingsWith = (syllable: string): string[] =>
  Object.keys(GUIDE.recordings).filter((key) => key.slice(0, -1) === syllable);

/** How learners know a sound: `iu` for `iou`. */
export const lettersOf = (part: Pair["part"], id: string): string =>
  part === "tone" ? id : TEXTS[part][id]?.letters ?? id;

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
