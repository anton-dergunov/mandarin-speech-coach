import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import type { Analysis } from "./analysis";
import { App } from "./App";
import { CoachError, type Spoken } from "./coach";
import { button, columns, inDetails, open, press, read, speak, THEIRS, times } from "./page";
import { stored } from "./stored";

it("lets one hear the phrase and each syllable before the first attempt", async () => {
  const { player, reference, coach } = await open("as-expected");
  expect(document.querySelector(".reference")).toBeNull();

  fireEvent.click(button("▶ Reference"));
  await waitFor(() => expect(player.play).toHaveBeenLastCalledWith([{ recording: THEIRS }], 1));
  expect(document.querySelectorAll(".column .reference")).toHaveLength(6);

  fireEvent.click(columns()[4]!);
  await waitFor(() => expect(player.play).toHaveBeenLastCalledWith(
    [{ recording: THEIRS, ...times(reference.target[4]!) }], 1));
  expect(screen.queryByRole("columnheader", { name: "Heard" })).toBeNull();
  expect(within(screen.getByLabelText("One syllable")).queryByText("▶ You")).toBeNull();
  expect(coach.say).toHaveBeenCalledTimes(1);
});

it("plays a syllable as soon as its times are known", async () => {
  const { player, reference, coach } = await open("as-expected");
  let answer!: (analysis: Analysis) => void;
  coach.analyzeSpoken.mockReturnValue(new Promise((resolve) => (answer = resolve)));

  fireEvent.click(columns()[2]!);
  expect(await screen.findByText("Fetching the voice…")).toBeTruthy();
  expect(player.play).not.toHaveBeenCalled();
  await act(async () => answer(reference));

  expect(player.play).toHaveBeenLastCalledWith(
    [{ recording: THEIRS, ...times(reference.target[2]!) }], 1);
  expect(screen.queryByText("Fetching the voice…")).toBeNull();
});

it("shows and plays only the reference where a syllable is missing", async () => {
  const missing = stored("wrong-sound");
  missing.pairs[3] = { target: 3, heard: null, wrong: [] };
  const { player, reference } = await open(missing);
  await speak();

  expect(columns()[3]!.querySelector(".said")).toBeNull();
  expect(columns()[3]!.querySelector(".reference")).not.toBeNull();
  fireEvent.click(columns()[3]!);
  await waitFor(() => expect(player.play).toHaveBeenLastCalledWith(
    [{ recording: THEIRS, ...times(reference.target[3]!) }], 1));
});

it("finds the right syllable of the reference after one too many", async () => {
  const { player, recording, reference } = await open("one-too-many");
  await speak();
  const added = columns().findIndex((one) => one.textContent!.includes("added"));
  expect(columns()[added]!.querySelector(".reference")).toBeNull();

  fireEvent.click(columns()[added]!);
  expect(player.play).not.toHaveBeenCalled();

  fireEvent.click(columns().at(-1)!);
  expect(player.play).toHaveBeenLastCalledWith([
    { recording, ...times(stored("one-too-many").target.at(-1)!) },
    { recording: THEIRS, ...times(reference.target.at(-1)!) },
  ], 1);
});

it("offers yours before theirs, for the phrase as for a syllable", async () => {
  await open("two-mistakes");
  await speak();

  const offered = (place: Element) =>
    [...place.querySelectorAll("button")].map((one) => one.textContent).filter((one) => one!.startsWith("▶"));
  expect(offered(document.querySelector("footer")!)).toEqual(["▶ You", "▶ Reference"]);
  expect(offered(screen.getByLabelText("One syllable"))).toEqual(["▶ You", "▶ Reference"]);
});

it("plays the whole word when asked to", async () => {
  const { player, recording, reference } = await open("two-mistakes");
  await speak();
  fireEvent.click(columns()[2]!);
  fireEvent.click(inDetails("word"));
  fireEvent.click(columns()[3]!);

  const word = (all: Analysis) => ({ start: all.target[2]!.start, end: all.target[3]!.end });
  expect(player.play).toHaveBeenLastCalledWith([
    { recording, ...word(stored("two-mistakes")) }, { recording: THEIRS, ...word(reference) },
  ], 1);
});

it("has a key for each voice, for phrase and syllable, and for the speed", async () => {
  const { player, recording, reference } = await open("two-mistakes");
  await speak(); // the first mistake, syllable 3, is chosen
  const last = () => player.play.mock.lastCall;
  const mine = stored("two-mistakes");

  press("p");
  expect(last()).toEqual([[{ recording }], 1]);
  press("p", true);
  expect(last()).toEqual([[{ recording, ...times(mine.target[3]!) }], 1]);
  press("s");
  press("r");
  await waitFor(() => expect(last()).toEqual([[{ recording: THEIRS }], 0.75]));
  press("s");
  press("r", true);
  await waitFor(() =>
    expect(last()).toEqual([[{ recording: THEIRS, ...times(reference.target[3]!) }], 0.5]));
  press("s");
  press("ArrowRight");
  expect(last()![0]).toHaveLength(2);
  expect(last()![1]).toBe(1);
});

it("asks for the reference on a wish, but never while somebody types", async () => {
  const { coach } = await open("as-expected");
  const field = screen.getByLabelText("Phrase");
  fireEvent.change(field, { target: { value: "今天天" } });
  press("r"); // the phrase is not looked at yet
  fireEvent.change(field, { target: { value: "今天天气" } });
  await waitFor(() => expect(coach.describe).toHaveBeenLastCalledWith("今天天气"));
  expect(coach.say).not.toHaveBeenCalled();

  await userEvent.click(screen.getByText("谢谢"));
  expect(coach.say.mock.calls).toEqual([["谢谢", null]]);
});

it("does not play a phrase that came too late", async () => {
  const { coach, player } = await open("as-expected");
  let answer!: (spoken: Spoken) => void;
  coach.say.mockReturnValue(new Promise((resolve) => (answer = resolve)));

  fireEvent.click(button("▶ Reference"));
  fireEvent.change(screen.getByLabelText("Phrase"), { target: { value: "谢谢" } });
  await act(async () => answer({ id: "1", voice: "cloud", fallback: false, sound: THEIRS }));

  expect(player.play).not.toHaveBeenCalled();
  // Once the other phrase is there, it does not get the curves of the first one.
  await waitFor(() => expect(document.querySelector(".column .reference")).toBeNull());
});

it("lets one practise without a reference voice, and says why only to who asks", async () => {
  const { coach, player, recording } = await open("two-mistakes");
  coach.say.mockRejectedValue(new CoachError("The voices are not installed.", true));
  await speak();

  expect(screen.queryByRole("alert")).toBeNull();
  fireEvent.click(columns()[5]!);
  expect(player.play).toHaveBeenLastCalledWith(
    [{ recording, ...times(stored("two-mistakes").target[5]!) }], 1);
  expect(screen.queryByRole("alert")).toBeNull();

  fireEvent.click(button("▶ Reference"));
  expect((await screen.findByRole("alert")).textContent).toBe("The voices are not installed.");
});

it("says once that another voice speaks in place of Google's", async () => {
  const { coach, player } = await open("as-expected");
  coach.say.mockResolvedValue({ id: "2", voice: "near", fallback: true, sound: THEIRS });

  fireEvent.click(button("▶ Reference"));
  expect((await screen.findByRole("alert")).textContent).toContain("Near, on this computer");
  fireEvent.click(screen.getByText("OK"));

  await userEvent.click(screen.getByText("谢谢"));
  await waitFor(() => expect(button("▶ Reference").disabled).toBe(false));
  fireEvent.click(button("▶ Reference"));
  await waitFor(() => expect(player.play).toHaveBeenCalledTimes(2));
  expect(screen.queryByRole("alert")).toBeNull();
});

it("asks Google again a while after another voice spoke", async () => {
  const { coach } = await open("as-expected");
  coach.say.mockResolvedValueOnce({ id: "2", voice: "near", fallback: true, sound: THEIRS });
  const later = vi.spyOn(globalThis, "setTimeout");
  press("r");
  await waitFor(() => expect(later.mock.calls.some(([, wait]) => wait === 60_000)).toBe(true));
  press("r");
  expect(coach.say).toHaveBeenCalledTimes(1);

  act(() => (later.mock.calls.find(([, wait]) => wait === 60_000)![0] as () => void)());
  press("r");

  expect(coach.say).toHaveBeenCalledTimes(2);
});

it("remembers the chosen voice, and asks it for the phrase that was heard already", async () => {
  const { coach, view, record, player } = await open("as-expected");
  const phrase = stored("as-expected").phrase;
  await userEvent.click(await screen.findByText("Near, man"));
  expect(coach.say).not.toHaveBeenCalled(); // nobody has asked for this phrase yet
  press("r");
  await waitFor(() => expect(coach.say).toHaveBeenLastCalledWith(phrase, "near"));
  await userEvent.click(screen.getByText("Cloud, woman"));
  expect(coach.say).toHaveBeenLastCalledWith(phrase, "cloud");

  view.unmount();
  render(<App coach={coach} record={record} player={player} />);
  await screen.findByText("Cloud, woman");
  await userEvent.click(screen.getByText("谢谢"));
  expect(coach.say).toHaveBeenLastCalledWith("谢谢", "cloud");
});

it("falls back to the best voice when the chosen one is gone", async () => {
  localStorage.setItem("voice", "gone");
  const { coach } = await open("as-expected");
  await screen.findByText("Near, man");

  fireEvent.click(button("▶ Reference"));

  await waitFor(() => expect(coach.say).toHaveBeenCalledWith(expect.anything(), null));
});

it("says where the reference took another tone that is right too", async () => {
  const neutral = stored("wrong-sound");
  Object.assign(neutral.target[3]!, { spoken: [4, 5] });
  const { coach, reference } = await open(neutral);
  reference.target[3]!.melody.tone = 5;
  coach.analyzeSpoken.mockResolvedValue(reference);
  await speak();

  await waitFor(() => expect(read(document.querySelector(".other-tone")!))
    .toBe("The reference is closer to (neutral tone) here, which is right too."));
});
