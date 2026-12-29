import { expect, it } from "vitest";
import type { Analysis } from "./analysis";
import { inRows, onScaleOf, rowLength } from "./comparison";
import { stored } from "./stored";

it("makes rows of about equal length", () => {
  expect(rowLength(6, 330)).toBe(6);
  expect(rowLength(7, 330)).toBe(4);
  expect(rowLength(15, 330)).toBe(5);
  expect(rowLength(15, 1000)).toBe(8);
  expect(rowLength(1, 0)).toBe(1);
  expect(inRows([1, 2, 3, 4, 5], 2)).toEqual([[1, 2], [3, 4], [5]]);
});

it("compares two attempts by their pitch, not by the median of each", () => {
  const earlier = stored("as-expected");
  const higher: Analysis = structuredClone(earlier);
  higher.pitch.voice!.median *= 2 ** (3 / 12);

  const points = earlier.target[0]!.melody.said.points!;
  onScaleOf(higher, earlier, 0)!.forEach((one, at) => expect(one).toBeCloseTo(points[at]! - 3, 5));
  expect(onScaleOf(earlier, stored("nothing-heard"), 0)).toBeNull();
});
