import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi, onTestFinished } from "vitest";
import { CoachError } from "./coach";
import { GUIDE, hasPage, lettersOf, SECOND_VOICE, SYLLABLES } from "./guide/content";
import { attempts, columns, open, press, read, setWidth, speak, THEIRS } from "./page";
import { outlineOf, stored } from "./stored";

const guide = () => screen.queryByLabelText("Guide");
const inGuide = () => within(guide()!);
const inDetail = () => within(screen.getByLabelText("One syllable", { selector: "section" }));
const title = () => read(guide()!.querySelector("h2")!);
const pairs = () => [...guide()!.querySelectorAll(".pair h4")].map(read);
const openGuide = () => fireEvent.click(screen.getByRole("button", { name: "Sounds and tones" }));

it("leads from the letter to how it is made, and puts first what was heard instead", async () => {
  await open("wrong-sound");
  await speak();

  fireEvent.click(inDetail().getByRole("button", { name: "q" }));

  expect(title()).toMatch(/^q/);
  expect(pairs()[0]).toBe("q or jmixed up here");
  expect(pairs().length).toBeGreaterThan(1);
  fireEvent.click(inGuide().getByRole("button", { name: "j" }));
  expect(title()).toMatch(/^j/);
  expect(pairs()[0]).toContain("j or q");
});

it("does not say that a sound was heard instead when it was heard as expected", async () => {
  await open("as-expected");
  await speak();
  fireEvent.click(columns()[3]!);

  fireEvent.click(inDetail().getAllByRole("button", { name: "q" })[0]!);

  expect(guide()!.textContent).not.toContain("mixed up here");
});

it("leads from a tone, and from the reason for a changed one, to what explains them", async () => {
  await open("two-mistakes");
  await speak();
  fireEvent.click(inDetail().getByRole("button", { name: "tone 4" }));
  expect(title()).toContain("Falling");

  fireEvent.click(columns()[4]!);
  expect(guide()).toBeNull();
  fireEvent.click(inDetail().getByText("third before third"));
  expect(title()).toBe("Third before third");
});

it("goes back page by page, and then to the syllable it came from", async () => {
  setWidth(390);
  await open("wrong-sound");
  await speak();
  fireEvent.click(columns()[3]!);
  fireEvent.click(inDetail().getByRole("button", { name: "q" }));
  fireEvent.click(inGuide().getByRole("button", { name: "ch" }));

  fireEvent.click(inGuide().getByLabelText("Back"));
  expect(title()).toMatch(/^q/);
  fireEvent.click(inGuide().getByLabelText("Back"));
  expect(guide()).toBeNull();
  expect(inDetail().getByText("Say")).toBeTruthy();

  fireEvent.click(inDetail().getByRole("button", { name: "q" }));
  press("Escape");
  expect(guide()).toBeNull();
  expect(screen.getByRole("dialog")).toBeTruthy();
});

it("puts a syllable together from its two sounds, and says why it is written as it is", async () => {
  await open("wrong-sound");
  await speak();
  fireEvent.click(columns()[3]!);
  fireEvent.click(inDetail().getByRole("button", { name: "qì" }));
  expect(title()).toMatch(/^qi/);
  expect(inGuide().getByLabelText("Hear 天气")).toBeTruthy();

  fireEvent.click(inGuide().getByText("All sounds and tones"));
  fireEvent.click(inGuide().getByText("All 411 syllables"));
  fireEvent.click(inGuide().getByRole("button", { name: "qu" }));

  expect(title()).toBe("qu");
  expect(guide()!.textContent).toContain("After j, q and x it is u");
  fireEvent.click(inGuide().getByRole("button", { name: "ü" }));
  expect(title()).toMatch(/^ü/);
});

it("has a page for every sound of every syllable, under the letters that learners know", async () => {
  for (const { initial, final } of SYLLABLES.values()) {
    if (initial) expect(hasPage("initial", initial)).toBe(true);
    expect(hasPage("final", final)).toBe(true);
  }
  expect([SYLLABLES.get("liu")!.final, lettersOf("final", "iou")]).toEqual(["iou", "iu"]);
  expect([SYLLABLES.get("shi")!.final, SYLLABLES.get("si")!.final]).toEqual(["i-zh", "i-z"]);
});

it("can be read before anything was recorded", async () => {
  await open("as-expected");
  openGuide();

  fireEvent.click(inGuide().getByRole("button", { name: /tone 3/ }));

  expect(title()).toContain("Low");
  await waitFor(() => expect(guide()!.querySelectorAll(".curve .band").length).toBeGreaterThan(0));
});

it("plays both words of a pair as one sound, the one of this page first", async () => {
  const { coach, player } = await open("wrong-sound");
  const said: Record<string, Blob> = { 鸡: new Blob(["ji"]), 七: new Blob(["qi"]) };
  coach.say.mockImplementation(async (word) =>
    ({ id: word, voice: "cloud", fallback: false, doubted: false, sound: said[word] ?? THEIRS }));
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "j" }));

  fireEvent.click(inGuide().getAllByText("▶ Both")[0]!);

  await waitFor(() => expect(player.play).toHaveBeenLastCalledWith(
    [{ recording: said["鸡"] }, { recording: said["七"] }], 1));
});

it("lets another voice say what it says better, a pair in one voice, and a chosen voice everything", async () => {
  // Whether the guide names another voice for a word depends on what its recordings are like.
  GUIDE.words["饿"]!.voice = SECOND_VOICE;
  onTestFinished(() => void delete GUIDE.words["饿"]!.voice);
  const { coach } = await open("wrong-sound");
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "e" }));
  fireEvent.click(inGuide().getByLabelText("Hear 饿"));
  await waitFor(() => expect(coach.say).toHaveBeenLastCalledWith("饿", SECOND_VOICE, false, false));
  fireEvent.click(inGuide().getByText("All sounds and tones"));
  fireEvent.click(inGuide().getByRole("button", { name: "q" }));

  // Both by the very same voice, also where another one would say 七 alone.
  fireEvent.click(inGuide().getAllByText("▶ Both")[0]!);
  await waitFor(() => expect(coach.say).toHaveBeenLastCalledWith("鸡", null, true, false));
  expect(coach.say).toHaveBeenCalledWith("七", null, true, false);

  await userEvent.click(screen.getByLabelText("Voice"));
  await userEvent.click(screen.getByText(/^Near/));
  fireEvent.click(inGuide().getByText("All sounds and tones"));
  fireEvent.click(inGuide().getByRole("button", { name: "d" }));
  fireEvent.click(inGuide().getByLabelText("Hear 大"));
  await waitFor(() => expect(coach.say).toHaveBeenLastCalledWith("大", "near", false, false));
});

it("says a word in a second voice, but never sends one when a voice on this computer was chosen", async () => {
  const { coach } = await open("wrong-sound");
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "d" }));

  fireEvent.click(await inGuide().findByLabelText("Hear 对 in another voice"));
  await waitFor(() => expect(coach.say).toHaveBeenLastCalledWith("对", SECOND_VOICE, false, false));

  await userEvent.click(screen.getByLabelText("Voice"));
  await userEvent.click(screen.getByText(/^Near/));
  expect(inGuide().queryByLabelText("Hear 对 in another voice")).toBeNull();
});

it("does not offer a second voice that says the word or the pair badly", async () => {
  await open("wrong-sound");
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "d" }));
  await inGuide().findByLabelText("Hear 对 in another voice");
  expect(inGuide().queryByLabelText("Hear 大 in another voice")).toBeNull();

  fireEvent.click(inGuide().getByText("All sounds and tones"));
  fireEvent.click(inGuide().getByRole("button", { name: "zh" }));
  const seconds = [...guide()!.querySelectorAll(".pair")].map((one) =>
    [read(one.querySelector("h4")!), one.querySelector("[aria-label='Both in another voice']") !== null]);
  expect(seconds).toContainEqual(["zh or j", false]);
  expect(seconds).toContainEqual(["zh or ch", true]);
});

it("marks a doubted word once it was heard, and compares with the voice that does not speak", async () => {
  const { coach } = await open("wrong-sound");
  coach.say.mockImplementation(async (id, voice) =>
    ({ id, voice: voice ?? "cloud", fallback: false, doubted: voice === SECOND_VOICE, sound: THEIRS }));
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "d" }));
  const second = await inGuide().findByLabelText("Hear 对 in another voice");
  expect(second.textContent).toBe("▶ AI 2");

  fireEvent.click(second);
  await waitFor(() => expect(second.textContent).toBe("▶ AI 2, not sure"));
  expect(inGuide().getByLabelText("Hear 对").textContent).toBe("▶ AI");

  await userEvent.click(screen.getByLabelText("Voice"));
  await userEvent.click(screen.getByText(/^Second/));
  fireEvent.click(inGuide().getByLabelText("Hear 对 in another voice"));
  await waitFor(() => expect(coach.say).toHaveBeenLastCalledWith("对", "cloud", false, false));
});

it("names what is a person and what is a synthetic voice, on everything that can be heard", async () => {
  await open("wrong-sound");
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "q" }));
  const tag = (one: HTMLElement) => one.querySelector(".by")?.textContent;

  expect(tag(inGuide().getByLabelText("Hear 七, a person"))).toBe("Person");
  expect(tag(await inGuide().findByLabelText("Hear 七 in an AI voice"))).toBe("AI");
  expect(tag(inGuide().getByLabelText("Hear 去"))).toBe("AI");
  expect(tag(inGuide().getByLabelText("Hear 去 in another voice"))).toBe("AI 2");
  const played = [...guide()!.querySelectorAll("button")].filter((one) => one.textContent!.includes("▶"));
  expect(played.filter((one) => !tag(one))).toEqual([]);
});

it("plays the person also when no voice can speak, and says why the voice is silent", async () => {
  const { coach, player } = await open("as-expected");
  coach.say.mockRejectedValue(new CoachError("The voices are not installed."));
  const person = new Blob(["person"]);
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, blob: async () => person })));
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "q" }));

  fireEvent.click(inGuide().getByLabelText("Hear 天气"));
  await waitFor(() => expect(inGuide().getByRole("status").textContent).toBe("The voices are not installed."));
  fireEvent.click(inGuide().getByText(/qī/, { selector: ".person" }));

  await waitFor(() => expect(player.play).toHaveBeenLastCalledWith([{ recording: person }], 1));
  expect(player.prepare).toHaveBeenCalledWith(person); // when the page opened, so that it starts at once
  expect(inGuide().getByRole("status").textContent).toBe("");
});

it("tries a word, and comes back to the phrase and its attempts", async () => {
  const { coach } = await open("wrong-sound");
  await speak();
  const phrase = stored("wrong-sound").phrase;
  coach.describe.mockImplementation(async (text) =>
    outlineOf(stored("wrong-sound")).slice(...(text === phrase ? [0] : [2, 4])));
  fireEvent.click(inDetail().getByRole("button", { name: "q" }));

  fireEvent.click(inGuide().getByLabelText("Say 天气"));

  await waitFor(() => expect(columns()).toHaveLength(2));
  expect(attempts()).toEqual([]);
  expect(title()).toMatch(/^q/);
  fireEvent.click(inGuide().getByLabelText("Say 去"));
  await userEvent.click(screen.getByText(/Back to/));
  await waitFor(() => expect(attempts()).toHaveLength(1));
  expect(screen.getByLabelText("Phrase")).toHaveProperty("value", phrase);
  expect(screen.queryByText(/Back to/)).toBeNull();
});

it("shows the word instead of the guide on a phone, and forgets the old phrase with a new one", async () => {
  setWidth(390);
  await open("as-expected");
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "x" }));

  fireEvent.click(inGuide().getByLabelText("Say 西"));

  expect(guide()).toBeNull();
  expect(screen.getByText(/Back to/)).toBeTruthy();
  openGuide();
  expect(title()).toMatch(/^x/);
  await act(async () =>
    void fireEvent.change(screen.getByLabelText("Phrase"), { target: { value: "谢谢" } }));
  expect(screen.queryByText(/Back to/)).toBeNull();
});

it("says that the voice is awaited only when it takes a while", async () => {
  const { coach } = await open("as-expected");
  let speak = () => {};
  coach.say.mockImplementation((id) => new Promise((done) => {
    speak = () => done({ id, voice: "cloud", fallback: false, doubted: false, sound: THEIRS });
  }));
  openGuide();
  fireEvent.click(inGuide().getByRole("button", { name: "x" }));
  const status = () => inGuide().getByRole("status").textContent;

  fireEvent.click(inGuide().getByLabelText("Hear 西"));

  expect(status()).toBe("");
  await waitFor(() => expect(status()).toBe("Fetching the voice…"));
  await act(async () => speak());
  await waitFor(() => expect(status()).toBe(""));
});

it("takes the whole page on a wish, and gives it back to try a word", async () => {
  const { coach, record } = await open("as-expected");
  openGuide();
  const main = document.querySelector("main")!;
  expect(main.hasAttribute("inert")).toBe(false);

  fireEvent.click(inGuide().getByLabelText("Make the guide large"));
  expect(main.hasAttribute("inert")).toBe(true);
  // What is covered cannot be used by a key either.
  press(" ");
  press("r");
  expect(record).not.toHaveBeenCalled();
  expect(coach.say).not.toHaveBeenCalled();

  press("Escape");
  expect(main.hasAttribute("inert")).toBe(false);
  expect(guide()).not.toBeNull();

  fireEvent.click(inGuide().getByLabelText("Make the guide large"));
  fireEvent.click(inGuide().getByRole("button", { name: "x" }));
  fireEvent.click(inGuide().getByLabelText("Say 西"));
  expect(main.hasAttribute("inert")).toBe(false);
  expect(guide()).not.toBeNull();
});
