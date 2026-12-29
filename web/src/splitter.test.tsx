import { cleanup, fireEvent, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { columns, open, setWidth, speak } from "./page";

// The test's browser knows no real pointer that could be held.
beforeEach(() => void vi.spyOn(HTMLElement.prototype, "setPointerCapture").mockImplementation(() => {}));

const splitter = () => screen.getByRole("separator");
const width = () => Number(splitter().getAttribute("aria-valuenow"));

it("gives the side column the width that it is dragged to, and remembers it", async () => {
  await open("as-expected");
  const usual = width();

  fireEvent.pointerMove(splitter(), { clientX: 100 });
  expect(width()).toBe(usual); // not held

  fireEvent.pointerDown(splitter(), { button: 0, clientX: 828 });
  fireEvent.pointerMove(splitter(), { clientX: 700 });
  fireEvent.pointerUp(splitter());
  fireEvent.pointerMove(splitter(), { clientX: 400 });
  expect(width()).toBe(usual + 128);

  cleanup();
  await open("as-expected");
  expect(width()).toBe(usual + 128);
  fireEvent.doubleClick(splitter());
  expect(width()).toBe(usual);
});

it("leaves room on both sides, also in a window that became narrower", async () => {
  await open("as-expected");
  fireEvent.pointerDown(splitter(), { button: 0, clientX: 800 });
  fireEvent.pointerMove(splitter(), { clientX: 0 });
  expect(width()).toBe(1200 - 560);
  fireEvent.pointerMove(splitter(), { clientX: 1200 });
  expect(width()).toBe(320);
  fireEvent.pointerMove(splitter(), { clientX: 0 });

  cleanup();
  setWidth(1000);
  await open("as-expected");
  expect(width()).toBe(1000 - 560);
});

it("moves with the arrow keys, which then do not choose a syllable", async () => {
  await open("as-expected");
  await speak();
  const [usual, chosen] = [width(), columns().findIndex((one) => one.getAttribute("aria-pressed") === "true")];

  fireEvent.keyDown(splitter(), { key: "ArrowLeft" });

  expect(width()).toBeGreaterThan(usual);
  expect(columns().findIndex((one) => one.getAttribute("aria-pressed") === "true")).toBe(chosen);
});
