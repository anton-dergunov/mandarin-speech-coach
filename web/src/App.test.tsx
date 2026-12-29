import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { App } from "./App";
import { type Coach, CoachError } from "./coach";
import { MicrophoneError, type Take } from "./recorder";
import { type Name, outlineOf, stored } from "./stored";

let width = 1200;
beforeEach(() => {
  width = 1200;
  vi.stubGlobal("ResizeObserver", class { observe() {} disconnect() {} });
  vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockImplementation(() => width);
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

/** The page with a coach that knows the phrase of the first result and answers with one after another. */
async function open(...names: Name[]) {
  const results = names.map(stored);
  const phrase = results[0]!.phrase;
  const coach = {
    status: vi.fn<Coach["status"]>(async () => "ready"),
    wake: vi.fn<Coach["wake"]>(),
    describe: vi.fn<Coach["describe"]>(async () => outlineOf(results[0]!)),
    analyze: vi.fn<Coach["analyze"]>(async () => results.shift()!),
  };
  const recording = new Blob(["sound"]);
  const take: Take = { stop: vi.fn(), finished: Promise.resolve(recording) };
  const record = vi.fn(async () => take);
  const player = { play: vi.fn(async () => {}), stop: vi.fn() };
  const view = render(<App coach={coach} record={record} player={player} />);
  fireEvent.change(screen.getByLabelText("Phrase"), { target: { value: phrase } });
  await waitFor(() => expect(columns()).toHaveLength(outlineOf(stored(names[0]!)).length));
  return { coach, record, player, recording, take, view };
}

const columns = () => [...document.querySelectorAll<HTMLButtonElement>(".column")];
const heard = () => columns().map((one) => one.querySelector(".heard")?.textContent);
const marked = () => columns().map((one) => one.querySelector("mark")?.textContent ?? "");
const attempts = () => [...document.querySelectorAll(".attempt")].map((one) => one.textContent);
async function speak() {
  const before = attempts().length;
  await waitFor(() => expect(screen.getByLabelText("Record")).toHaveProperty("disabled", false));
  fireEvent.click(screen.getByLabelText("Record"));
  await waitFor(() => expect(attempts()).toHaveLength(before + 1));
}

it("shows how to say the phrase before anybody has spoken", async () => {
  await open("as-expected");

  expect(columns().map((one) => one.querySelector(".pinyin")!.textContent))
    .toEqual(["jīn", "tiān", "tiān", "qì", "hěn", "hǎo"]);
  expect(columns()[4]!.textContent).toContain("3→2");
  expect(columns()[4]!.querySelector(".pinyin")!.className).toContain("tone-2");
  expect(document.querySelectorAll(".heard")).toHaveLength(0);
});

it("marks nothing when all was heard as expected", async () => {
  await open("as-expected");
  await speak();

  expect(heard()[3]).toBe("qì气");
  expect(marked().join("")).toBe("");
  expect(attempts()).toEqual(["1as expected"]);
});

it("marks a wrong tone on the whole syllable, and opens the first one", async () => {
  await open("two-mistakes");
  await speak();

  expect(marked()).toEqual(["", "", "", "qí", "", "hào"]);
  expect(attempts()).toEqual(["12 differ"]);
  const detail = within(screen.getByLabelText("One syllable"));
  expect(detail.getByText("Sound").nextSibling!.textContent).toBe("Heard as expected.");
  expect(detail.getByText("Tone").nextSibling!.textContent)
    .toBe("Heard qí, tone 2: rises. Expected: tone 4, falls steeply.");
});

it("marks only the consonant when only that is wrong", async () => {
  await open("wrong-sound");
  await speak();

  expect(marked()).toEqual(["", "", "", "j", "", ""]);
  const detail = within(screen.getByLabelText("One syllable"));
  expect(detail.getByText("Sound").nextSibling!.textContent).toBe("Heard j in place of q.");
  expect(detail.getByText("Tone").nextSibling!.textContent).toMatch(/^Heard as expected/);
});

it("gives a syllable too many a column of its own", async () => {
  await open("one-too-many");
  await speak();

  expect(columns()).toHaveLength(6);
  const added = columns().findIndex((one) => one.textContent!.includes("added"));
  fireEvent.click(columns()[added]!);
  expect(screen.getByLabelText("One syllable").textContent).toContain("in addition");
});

it("says once that nothing was heard, and not six times that something is missing", async () => {
  const { player, recording } = await open("nothing-heard");
  await speak();

  expect(screen.getByRole("alert").textContent).toContain("Nothing was heard");
  expect(document.body.textContent).not.toContain("missing");
  expect(attempts()).toEqual(["1nothing heard"]);
  fireEvent.click(screen.getByText("▶ Play"));
  expect(player.play).toHaveBeenCalledWith(recording, undefined, undefined);
});

it("puts a long phrase into boxes of equal length on a phone", async () => {
  width = 366;
  await open("long");

  const rows = [...document.querySelectorAll(".row")];
  expect(rows.map((one) => one.children.length)).toEqual([5, 5, 5]);
});

it("gives the reason for a missing curve", async () => {
  await open("long");
  await speak();

  expect(columns()[8]!.textContent).toContain("too little voice");
});

it("plays a syllable on a tap, and shows it in a sheet on a phone", async () => {
  width = 390;
  const { player, recording } = await open("two-mistakes");
  await speak();
  expect(screen.queryByRole("dialog")).toBeNull();

  fireEvent.click(columns()[5]!);

  const { start, end } = stored("two-mistakes").target[5]!;
  expect(player.play).toHaveBeenLastCalledWith(recording, start, end);
  expect(screen.getByRole("dialog").textContent).toContain("hǎo");
  fireEvent.keyDown(window, { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
});

it("keeps the attempts at every phrase, and shows the one before in the curve", async () => {
  const { coach } = await open("two-mistakes", "one-mistake");
  await speak();
  expect(document.querySelector(".key-before")).toBeNull();
  await speak();
  expect(attempts()).toEqual(["21 differs", "12 differ"]);
  expect(document.querySelector(".key-before")).not.toBeNull();

  const phrase = stored("two-mistakes").phrase;
  coach.describe.mockImplementation(async (text) =>
    outlineOf(stored(text === phrase ? "two-mistakes" : "long")));
  await userEvent.click(screen.getByText("谢谢"));
  await waitFor(() => expect(attempts()).toEqual([]));
  await userEvent.click(within(document.querySelector<HTMLElement>(".menu")!).getByText(phrase));
  await waitFor(() => expect(attempts()).toHaveLength(2));
});

it("records with the space bar, also after a tap on a syllable, but not while typing", async () => {
  const { record, coach } = await open("two-mistakes", "one-mistake");
  await speak();
  columns()[2]!.focus();
  fireEvent.keyDown(columns()[2]!, { key: " " });
  await waitFor(() => expect(attempts()).toHaveLength(2));
  expect(record).toHaveBeenCalledTimes(2);
  expect(coach.wake).toHaveBeenCalledTimes(2);

  fireEvent.keyDown(screen.getByLabelText("Phrase"), { key: " " });
  expect(record).toHaveBeenCalledTimes(2);
});

it("asks to speak only once the recorder runs, and stops by hand", async () => {
  const { record, take } = await open("as-expected");
  let begin!: () => void;
  let finish!: (sound: Blob) => void;
  take.finished = new Promise((resolve) => (finish = resolve));
  record.mockImplementation(() => new Promise((resolve) => (begin = () => resolve(take))));

  fireEvent.click(screen.getByLabelText("Record"));
  expect(screen.queryByText("Speak now")).toBeNull();
  await act(async () => begin());
  expect(screen.getByText("Speak now")).toBeTruthy();
  fireEvent.click(screen.getByLabelText("Stop"));
  expect(take.stop).toHaveBeenCalled();
  await act(async () => finish(new Blob(["sound"])));
  expect(attempts()).toHaveLength(1);
});

it("says what is wrong with the microphone, and lets one try again", async () => {
  const { record } = await open("as-expected");
  record.mockRejectedValueOnce(new MicrophoneError("No microphone was found."));

  fireEvent.click(screen.getByLabelText("Record"));

  expect((await screen.findByRole("alert")).textContent).toBe("No microphone was found.");
  await speak();
  expect(screen.queryByRole("alert")).toBeNull();
});

it("sends the same recording again when the server did not answer", async () => {
  const { coach, recording } = await open("as-expected");
  coach.analyze.mockRejectedValueOnce(new CoachError("The server does not answer.", true));

  fireEvent.click(screen.getByLabelText("Record"));
  fireEvent.click(await screen.findByText("Send again"));

  await waitFor(() => expect(attempts()).toHaveLength(1));
  expect(coach.analyze.mock.calls.map(([sound]) => sound)).toEqual([recording, recording]);
});

it("does not offer to send a recording again that cannot be used", async () => {
  const { coach } = await open("as-expected");
  coach.analyze.mockRejectedValueOnce(new CoachError("The recording is silent."));

  fireEvent.click(screen.getByLabelText("Record"));

  expect((await screen.findByRole("alert")).textContent).toBe("The recording is silent.");
});

it("explains a phrase that cannot be used, and does not record it", async () => {
  const { coach } = await open("as-expected");
  coach.describe.mockRejectedValue(new CoachError("The speech model does not know “碗”."));

  fireEvent.change(screen.getByLabelText("Phrase"), { target: { value: "一碗饭" } });

  expect((await screen.findByRole("alert")).textContent).toContain("碗");
  expect(columns()).toHaveLength(0);
  expect(screen.getByLabelText("Record")).toHaveProperty("disabled", true);
});

it("says that it is getting ready while the model loads", async () => {
  const { coach, view, record, player } = await open("as-expected");
  view.unmount();
  coach.status.mockResolvedValue("loading");
  render(<App coach={coach} record={record} player={player} />);

  expect(await screen.findByText("Getting ready…")).toBeTruthy();
});
