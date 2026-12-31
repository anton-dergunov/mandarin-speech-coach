import type { Analysis, ExpectedSyllable } from "./analysis";

/**
 * All that the page knows about the analysis. Today a server on the same computer does it. Later it
 * may run on the device itself (plan 13), and then only this file changes.
 */
export interface Coach {
  status(): Promise<Status>;
  /** Somebody begins to speak: be ready when the recording comes. */
  wake(): void;
  describe(phrase: string): Promise<ExpectedSyllable[]>;
  analyze(recording: Blob, phrase: string): Promise<Analysis>;
  /** The voices that can say a phrase, the best first. */
  voices(): Promise<Voice[]>;
  /**
   * Without a voice the best one speaks. Google's voices get the text of the phrase. Another one speaks
   * where the recording of the wanted voice was rejected, but not if it has to be `exact`.
   * `slow`: the voice's slow recording, where one was made in advance.
   */
  say(phrase: string, voice: string | null, exact: boolean, slow?: boolean): Promise<Spoken>;
  /** Of what a voice has said. Waits for the speech model, which `say` does not. */
  analyzeSpoken(id: string): Promise<Analysis>;
}

export interface Voice {
  id: string;
  name: string;
  speaker: "woman" | "man";
  runs: "local" | "google";
  /** Whether it is set up. What it has said before always plays. */
  speaks_new_phrases: boolean;
}

/** A phrase said by a reference voice. */
export interface Spoken {
  id: string;
  /** The voice that really spoke. */
  voice: string;
  /** Google could not, so a voice on this computer did. */
  fallback: boolean;
  /** A check did not hear the phrase in it. Without a doubt it is still not proven to be right. */
  doubted: boolean;
  sound: Blob;
}

export type Status = "loading" | "ready" | "failed";

/** A problem with a message for the learner. */
export class CoachError extends Error {
  /** `retry`: the recording is fine, and sending it again may work. */
  constructor(message: string, readonly retry = false) {
    super(message);
  }
}

export const serverCoach: Coach = {
  async status() {
    return (await ask<{ model: Status }>("/api/health")).model;
  },
  wake() {
    fetch("/api/wake", { method: "POST" }).catch(() => {}); // `analyze` will say what is wrong
  },
  describe(phrase) {
    return ask(`/api/phrases?${new URLSearchParams({ text: phrase })}`);
  },
  analyze(recording, phrase) {
    const body = new FormData();
    body.append("recording", recording, "recording");
    body.append("phrase", phrase);
    return ask("/api/analyses", { method: "POST", body });
  },
  voices() {
    return ask("/api/voices");
  },
  async say(phrase, voice, exact, slow) {
    const made = await ask<Omit<Spoken, "sound">>("/api/references", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phrase, exact, ...(voice && { voice }), ...(slow && { slow }) }),
    });
    const answer = await reach(`/api/references/${made.id}/sound`);
    if (!answer.ok) throw await problemIn(answer);
    return { ...made, sound: await answer.blob() };
  },
  analyzeSpoken(id) {
    return ask(`/api/references/${id}/analysis`);
  },
};

async function ask<T>(url: string, init?: RequestInit): Promise<T> {
  const answer = await reach(url, init);
  if (!answer.ok) throw await problemIn(answer);
  try {
    return await answer.json();
  } catch {
    // Whatever stands between page and server may answer with something else than JSON.
    throw await problemIn(answer);
  }
}

async function reach(url: string, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(url, init);
  } catch {
    throw new CoachError("The server does not answer. Is it still running?", true);
  }
}

async function problemIn(answer: Response): Promise<CoachError> {
  const content: { detail?: unknown } | null = await answer.json().catch(() => null);
  const detail = content?.detail;
  const known = typeof detail === "string";
  return new CoachError(known ? detail : "The server failed. Its window says why.",
    !known || answer.status >= 500);
}
