import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { App } from "./App";
import { CoachError } from "./coach";
import { attempts, button, columns, heard, marked, marksIn, open, read, row, setWidth, speak, THEIRS, times } from "./page";
import { MicrophoneError } from "./recorder";
import { outlineOf, stored } from "./stored";

it("shows how to say the phrase before anybody has spoken", async () => {
  await open("as-expected");

  expect(columns().map((one) => one.querySelector(".pinyin")!.textContent))
    .toEqual(["jīn", "tiān", "tiān", "qì", "hěn", "hǎo"]);
  expect(read(columns()[4]!.querySelector(".change")!)).toBe("(tone 3)→(tone 2)");
  expect(columns()[3]!.querySelector(".change")!.textContent).toBe("");
  expect(columns()[4]!.querySelector(".pinyin")!.className).toContain("tone-2");
  expect(document.querySelectorAll(".heard")).toHaveLength(0);
});

it("marks nothing when all was heard as expected", async () => {
  await open("as-expected");
  await speak();

  expect(heard()[3]).toBe("4qì气");
  expect(marked().flat()).toEqual([]);
  expect(attempts()).toEqual(["1as expected"]);
});

it("marks a wrong tone on the contour alone, and opens the first one", async () => {
  await open("two-mistakes");
  await speak();

  expect(marked()).toEqual([[], [], [], ["(tone 2)"], [], ["(tone 4)"]]);
  expect(attempts()).toEqual(["12 differ"]);
  expect(row("Sound")).toEqual(["qi", "qi(as expected)"]);
  expect(row("Tone")).toEqual(["(tone 4)falls steeply", "(tone 2)rises"]);
});

it("marks only the consonant when only that is wrong", async () => {
  await open("wrong-sound");
  await speak();

  expect(marked()).toEqual([[], [], [], ["j"], [], []]);
  expect(row("Sound")).toEqual(["qi", "ji"]);
  expect(row("Tone")).toEqual(["(tone 4)falls steeply", "(tone 4)(as expected)falls steeply"]);
  expect(marksIn(screen.getByLabelText("One syllable"))).toEqual(["j"]);
});

it("marks sound and tone apart when both are wrong", async () => {
  const both = stored("wrong-sound");
  both.pairs[3]!.wrong = ["initial", "tone"];
  Object.assign(both.heard[3]!, { pinyin: "yi1", written: "yi1", initial: "", final: "i", tone: 1, spoken: [1] });
  await open(both);
  await speak();

  // Without an initial there is no letter to mark, so the whole syllable is.
  expect(marked()[3]).toEqual(["(tone 1)", "yī"]);
  expect(marksIn(screen.getByLabelText("One syllable"))).toEqual(["yi", "(tone 1)"]);
});

it("writes a neutral syllable as dictionaries do, so there is no change to show", async () => {
  const neutral = stored("wrong-sound");
  Object.assign(neutral.target[3]!, { written: "qi5", spoken: [5, 4], reason: "neutral in this word" });
  await open(neutral);
  await speak();

  expect(read(columns()[3]!.querySelector(".target .pinyin")!)).toBe("qi");
  expect(read(columns()[3]!.querySelector(".change")!)).toBe("");
  expect(read(document.querySelector(".why")!)).toBe("neutral in this word");
});

it("shows every accepted tone, the neutral one too, and where they come from", async () => {
  const neutral = stored("wrong-sound");
  Object.assign(neutral.target[3]!, { spoken: [5, 4], reason: "often neutral when repeated" });
  await open(neutral);
  await speak();

  expect(read(columns()[3]!.querySelector(".change")!)).toBe("(tone 4)→(neutral tone)");
  expect(row("Tone")[0]).toBe("(neutral tone) or (tone 4)short and light");
  expect(read(document.querySelector(".why")!)).toBe("Dictionary: (tone 4) · often neutral when repeated");
});

it("says once in the details that a syllable is missing", async () => {
  const missing = stored("wrong-sound");
  missing.pairs[3] = { target: 3, heard: null, wrong: [] };
  await open(missing);
  await speak();

  expect(marked()[3]).toEqual(["missing"]);
  expect(row("Sound")).toEqual(["qi", "not heard"]);
  expect(row("Tone")).toEqual(["(tone 4)falls steeply"]);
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
  const { player, yours } = await open("nothing-heard");
  await speak();

  expect(screen.getByRole("alert").textContent).toContain("Nothing was heard");
  expect(document.body.textContent).not.toContain("missing");
  expect(attempts()).toEqual(["1nothing heard"]);
  fireEvent.click(button("▶ You"));
  expect(player.play).toHaveBeenCalledWith([yours], 1);
});

it("puts a long phrase into boxes of equal length on a phone", async () => {
  setWidth(366);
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
  setWidth(390);
  const { player, yours, reference } = await open("two-mistakes");
  await speak();
  expect(screen.queryByRole("dialog")).toBeNull();

  fireEvent.click(columns()[5]!);

  expect(player.play).toHaveBeenLastCalledWith([
    { ...yours, ...times(stored("two-mistakes").target[5]!) },
    { recording: THEIRS, ...times(reference.target[5]!) },
  ], 1);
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
