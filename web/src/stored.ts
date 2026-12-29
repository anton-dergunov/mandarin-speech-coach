/** For tests: real results that the Python tests hold up to date (`tests/stored.py`). */

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { Analysis, ExpectedSyllable } from "./analysis";

export type Name = "as-expected" | "one-mistake" | "two-mistakes" | "wrong-sound" | "one-too-many"
  | "nothing-heard" | "long";

export function stored(name: Name): Analysis {
  return JSON.parse(readFileSync(resolve(`../tests/data/analyses/${name}.json`), "utf-8"));
}

/** The phrase of a result as it is described before anybody has said it. */
export function outlineOf(analysis: Analysis): ExpectedSyllable[] {
  return analysis.target.map(({ melody, start: _, end: __, confidence: ___, ...one }) =>
    ({ ...one, expected: melody.expected }));
}
