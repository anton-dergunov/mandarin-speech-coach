import { expect, it } from "vitest";
import marks from "../../tests/data/tone_marks.json";
import { withToneMark } from "./pinyin";

it("puts the tone mark where the library puts it", () => {
  for (const [numbered, marked] of marks.marks) expect(withToneMark(numbered!)).toBe(marked);
});
