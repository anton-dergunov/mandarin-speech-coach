/** For the tests of the page: the whole of it, with a stand-in for all that it talks to. */

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, vi } from "vitest";
import type { Analysis } from "./analysis";
import { App, OWN_VOLUME } from "./App";
import type { Coach, Spoken, Voice } from "./coach";
import type { Player } from "./player";
import type { Take } from "./recorder";
import { SECOND_VOICE } from "./guide/content";
import { type Name, outlineOf, stored } from "./stored";

let width = 1200;
export const setWidth = (pixels: number) => void (width = pixels);
beforeEach(() => {
  width = 1200;
  // As in a new Chromium, which answers with a promise.
  HTMLElement.prototype.scrollIntoView = vi.fn(async () => {});
  vi.stubGlobal("ResizeObserver", class { observe() {} disconnect() {} });
  vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockImplementation(() => width);
});
afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

export const VOICES: Voice[] = [
  { id: "cloud", name: "Cloud", speaker: "woman", runs: "google", speaks_new_phrases: true },
  { id: SECOND_VOICE, name: "Second", speaker: "woman", runs: "google", speaks_new_phrases: true },
  { id: "near", name: "Near", speaker: "man", runs: "local", speaks_new_phrases: true },
];
/** What the reference voice says comes later in its recording than in the learner's. */
export const LATER = 10;
export const THEIRS = new Blob(["theirs"]);

export function saidByReference(like: Analysis): Analysis {
  const later = structuredClone(like);
  for (const one of later.target) {
    one.start += LATER;
    one.end += LATER;
  }
  return later;
}

/** The page with a coach that knows the phrase of the first result and answers with one after another. */
export async function open(...given: (Name | Analysis)[]) {
  const results = given.map((one) => (typeof one === "string" ? stored(one) : one));
  const outline = outlineOf(results[0]!);
  const phrase = results[0]!.phrase;
  const coach = {
    status: vi.fn<Coach["status"]>(async () => "ready"),
    wake: vi.fn<Coach["wake"]>(),
    describe: vi.fn<Coach["describe"]>(async () => outline),
    analyze: vi.fn<Coach["analyze"]>(async () => results.shift()!),
    voices: vi.fn<Coach["voices"]>(async () => VOICES),
    say: vi.fn<Coach["say"]>(async (_, voice): Promise<Spoken> =>
      ({ id: "1", voice: voice ?? "cloud", fallback: false, doubted: false, sound: THEIRS })),
    analyzeSpoken: vi.fn<Coach["analyzeSpoken"]>(async () => reference),
  };
  const reference = saidByReference(stored(typeof given[0] === "string" ? given[0] : "wrong-sound"));
  const recording = new Blob(["sound"]);
  /** What the player gets of it. */
  const yours = { recording, volume: OWN_VOLUME };
  const take: Take = { stop: vi.fn(), finished: Promise.resolve(recording) };
  const record = vi.fn(async () => take);
  const player = {
    play: vi.fn<Player["play"]>(async () => {}), stop: vi.fn(),
    prepare: vi.fn<Player["prepare"]>(async () => {}),
  };
  const view = render(<App coach={coach} record={record} player={player} />);
  fireEvent.change(screen.getByLabelText("Phrase"), { target: { value: phrase } });
  await waitFor(() => expect(columns()).toHaveLength(outline.length));
  await waitFor(() => expect(button("▶ Reference").disabled).toBe(false));
  return { coach, record, player, recording, yours, take, view, reference };
}

/** In the row at the bottom, not in the details of a syllable. */
export const button = (text: string) =>
  within(document.querySelector<HTMLElement>("footer")!).getByText<HTMLButtonElement>(text);
export const inDetails = (text: string) => within(screen.getByLabelText("One syllable")).getByText(text);
export const press = (key: string, shiftKey = false) =>
  fireEvent.keyDown(window, { key: shiftKey ? key.toUpperCase() : key, shiftKey });
export const times = ({ start, end }: { start: number; end: number }) => ({ start, end });

export const columns = () => [...document.querySelectorAll<HTMLButtonElement>(".column")];
export const heard = () => columns().map((one) => one.querySelector(".heard")?.textContent);
/** The yellow parts of each column: letters, or the name of a tone. */
export const marked = () => columns().map(marksIn);
export const marksIn = (place: Element) => [...place.querySelectorAll("mark")].map(read);
/** As a reader with eyes or a screen reader gets it. */
export function read(place: Element): string {
  const copy = place.cloneNode(true) as Element;
  copy.querySelectorAll("[role=img]").forEach((one) => one.replaceWith(`(${one.getAttribute("aria-label")})`));
  return copy.textContent!;
}
/** What the details say about "Sound" or "Tone", one text for each cell. */
export const row = (name: string) =>
  [...screen.getByRole("rowheader", { name }).parentElement!.querySelectorAll("td")].map(read);
export const attempts = () => [...document.querySelectorAll(".attempt")].map((one) => one.textContent);
export async function speak() {
  const before = attempts().length;
  await waitFor(() => expect(screen.getByLabelText("Record")).toHaveProperty("disabled", false));
  fireEvent.click(screen.getByLabelText("Record"));
  await waitFor(() => expect(attempts()).toHaveLength(before + 1));
}
