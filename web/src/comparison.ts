import type {
  Analysis, ExpectedSyllable, Part, Points, Shape, SpokenSyllable, TargetSyllable, Tone,
} from "./analysis";
import { usualTone } from "./pinyin";

export interface Attempt {
  recording: Blob;
  analysis: Analysis;
}

/** One column of the page: a syllable of the phrase, what was heard in its place, or both. */
export interface Column {
  target: SpokenSyllable | null;
  /** The shape to aim for. */
  tone: Tone | null;
  expected: Shape | null;
  said: TargetSyllable | null;
  /** Undefined as long as there is nothing to compare. */
  heard?: SpokenSyllable | null;
  wrong: Part[];
}

export const nothingHeard = (analysis: Analysis): boolean => analysis.heard.length === 0;

export function columnsOf(outline: ExpectedSyllable[], analysis: Analysis | null): Column[] {
  if (!analysis) {
    return outline.map((one) => ({
      target: one, tone: usualTone(one), expected: one.expected, said: null, wrong: [],
    }));
  }
  const silent = nothingHeard(analysis);
  return analysis.pairs.map((pair) => {
    const target = pair.target === null ? null : analysis.target[pair.target]!;
    return {
      target,
      tone: target && target.melody.tone,
      expected: target && target.melody.expected,
      said: silent ? null : target,
      heard: silent ? undefined : pair.heard === null ? null : analysis.heard[pair.heard]!,
      wrong: pair.wrong,
    };
  });
}

export const differs = (column: Column): boolean =>
  column.heard !== undefined && (!column.heard || !column.target || column.wrong.length > 0);

/** Where to look first: the first difference, else the beginning. */
export const firstToLookAt = (columns: Column[]): number =>
  Math.max(0, columns.findIndex(differs));

/** So many columns in a row that all rows are about equally long. */
export function rowLength(count: number, width: number): number {
  const most = Math.max(1, Math.floor(width / (width < 560 ? 52 : 76)));
  return Math.ceil(count / Math.ceil(count / most));
}

export function inRows<T>(all: T[], length: number): T[][] {
  return Array.from({ length: Math.ceil(all.length / length) }, (_, row) =>
    all.slice(row * length, (row + 1) * length));
}

/** One scale for all attempts at a phrase, so that their curves can be compared by eye. */
export function scaleOf(outline: ExpectedSyllable[], attempts: Attempt[]): [number, number] {
  const shapes = [
    ...outline.map((one) => one.expected),
    ...attempts.flatMap(({ analysis }) => analysis.target.map((one) => one.melody.expected)),
  ];
  const said = attempts.flatMap(({ analysis }) =>
    analysis.target.flatMap((one) => one.melody.said.points ?? []));
  const known = said.filter((one) => one !== null);
  const edges = shapes.flatMap(({ points, spread }) =>
    points.flatMap((point, at) => [point - spread[at]!, point + spread[at]!]));
  return [Math.min(-6, ...known, ...edges) - 0.5, Math.max(5, ...known, ...edges) + 0.5];
}

/**
 * A curve of an earlier attempt on the scale of a later one. Each is drawn around the median of its
 * own voice, and that differs a little from attempt to attempt.
 */
export function onScaleOf(later: Analysis, earlier: Analysis, position: number): Points | null {
  const points = earlier.target[position]?.melody.said.points;
  const [from, to] = [earlier.pitch.voice?.median, later.pitch.voice?.median];
  if (!points || !from || !to || nothingHeard(earlier)) return null;
  const shift = 12 * Math.log2(from / to);
  return points.map((one) => (one === null ? null : one + shift));
}
