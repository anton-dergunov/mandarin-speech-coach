import { expect, it } from "vitest";
import { EndOfSpeech } from "./silence";

const level = (decibels: number) => 10 ** (decibels / 20);

/** Seconds until it stops, or null. Each part is a loudness in decibels and a length. */
function stopsAfter(...parts: [decibels: number, seconds: number][]): number | null {
  const end = new EndOfSpeech();
  let now = 0;
  for (const [decibels, seconds] of parts) {
    for (let left = seconds; left > 1e-9; left -= 0.05) {
      now += 0.05;
      // A voice and a room are never quite even.
      if (end.hear(level(decibels + (Math.round(now * 20) % 3) - 1), now)) return now;
    }
  }
  return null;
}

it("stops two seconds after the last word", () => {
  expect(stopsAfter([-60, 1], [-25, 1.5], [-60, 5])).toBeCloseTo(4.6, 0);
});
it("waits as long as nobody has spoken", () => {
  expect(stopsAfter([-60, 20])).toBeNull();
});
it("lets a speaker pause", () => {
  expect(stopsAfter([-60, 1], [-25, 1], [-60, 1.5], [-25, 1], [-60, 1])).toBeNull();
});
it("works in a noisy room, and with a quiet voice", () => {
  expect(stopsAfter([-42, 1], [-24, 1.5], [-42, 5])).toBeCloseTo(4.6, 0);
  expect(stopsAfter([-70, 1], [-48, 1.5], [-70, 5])).toBeCloseTo(4.6, 0);
});
it("leaves it to the hand where speech hardly stands out", () => {
  expect(stopsAfter([-30, 1], [-22, 2], [-30, 10])).toBeNull();
});
it("does not take a click for speech, nor a microphone that begins with pure silence", () => {
  expect(stopsAfter([-15, 0.2], [-60, 10])).toBeNull();
  expect(stopsAfter([-60, 1], [-20, 0.05], [-60, 10])).toBeNull();
  expect(stopsAfter([-200, 0.5], [-55, 1], [-25, 1], [-55, 5])).toBeCloseTo(4.6, 0);
});
it("hears somebody who speaks at once", () => {
  expect(stopsAfter([-25, 1.5], [-60, 5])).toBeCloseTo(3.6, 0);
});
