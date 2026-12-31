import { useCallback, useRef, useState } from "react";
import type { Analysis } from "./analysis";
import type { Coach, Spoken } from "./coach";

/** Google may refuse for a moment, when it is asked too often. */
const SUBSTITUTE_MILLISECONDS = 60_000;

interface Asked {
  spoken: Promise<Spoken>;
  analysis: Promise<Analysis>;
}

interface Known {
  spoken: Spoken;
  /** Comes later: it waits for the speech model. */
  analysis?: Analysis;
}

export interface ReferenceVoice {
  /** What is there already. */
  known(phrase: string, voice: string | null, exact?: boolean, slow?: boolean): Known | undefined;
  /** Whether it was asked for, also if it is not there yet. */
  wanted(phrase: string, voice: string | null, slow?: boolean): boolean;
  /**
   * Asks once for each phrase and voice. Again after a failure, or some time after a substitute.
   * `exact`: this voice, also where another one says the phrase better.
   * `slow`: its slow recording, where there is one. Otherwise the clear one comes.
   */
  ask(phrase: string, voice: string | null, exact?: boolean, slow?: boolean): Asked;
}

/** What the reference voices have said since the page was opened. */
export function useReference(coach: Coach): ReferenceVoice {
  const [found, setFound] = useState<Record<string, Known>>({});
  const asked = useRef(new Map<string, Asked>());

  const ask = useCallback((phrase: string, voice: string | null, exact = false, slow = false) => {
    const key = keyOf(phrase, voice, exact, slow);
    const before = asked.current.get(key);
    if (before) return before;
    const spoken = coach.say(phrase, voice, exact, slow);
    const analysis = spoken.then((one) => coach.analyzeSpoken(one.id));
    const now = { spoken, analysis };
    asked.current.set(key, now);
    const forget = () => void asked.current.delete(key);
    spoken.then((one) => {
      setFound((all) => ({ ...all, [key]: { ...all[key], spoken: one } }));
      if (one.fallback) setTimeout(forget, SUBSTITUTE_MILLISECONDS);
    }, forget);
    Promise.all([spoken, analysis]).then(
      ([one, its]) => setFound((all) => ({ ...all, [key]: { spoken: one, analysis: its } })), forget);
    return now;
  }, [coach]);

  return {
    ask,
    known: (phrase, voice, exact, slow) => found[keyOf(phrase, voice, exact, slow)],
    wanted: (phrase, voice, slow) => asked.current.has(keyOf(phrase, voice, false, slow)),
  };
}

const keyOf = (phrase: string, voice: string | null, exact = false, slow = false): string =>
  `${voice ?? ""}${exact ? "!" : ""}${slow ? "~" : ""} ${phrase}`;
