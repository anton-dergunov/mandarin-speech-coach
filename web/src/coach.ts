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
};

async function ask<T>(url: string, init?: RequestInit): Promise<T> {
  let answer: Response;
  try {
    answer = await fetch(url, init);
  } catch {
    throw new CoachError("The server does not answer. Is it still running?", true);
  }
  // Whatever stands between page and server may answer with something else than JSON.
  const content: unknown = await answer.json().catch(() => null);
  if (answer.ok && content !== null) return content as T;
  const detail = (content as { detail?: unknown } | null)?.detail;
  const known = typeof detail === "string";
  throw new CoachError(known ? detail : "The analysis failed. The server's window says why.",
    !known || answer.status >= 500);
}
