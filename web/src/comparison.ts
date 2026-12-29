import type {
  Analysis, ExpectedSyllable, Part, PhraseSyllable, Points, Shape, SpokenSyllable, TargetSyllable,
  Tone,
} from "./analysis";
import { usualTone } from "./pinyin";

export interface Attempt {
  recording: Blob;
  analysis: Analysis;
}

/** One column of the page: a syllable of the phrase, what was heard in its place, or both. */
export interface Column {
  /** In the phrase. Null for a syllable too many. */
  position: number | null;
  target: PhraseSyllable | null;
  /** The shape to aim for. */
  tone: Tone | null;
  expected: Shape | null;
  /** Null before the first attempt, and for a missing syllable: its times mean nothing. */
  said: TargetSyllable | null;
  /** The same syllable from the reference voice. */
  reference: TargetSyllable | null;
  /** Undefined as long as there is nothing to compare. */
  heard?: SpokenSyllable | null;
  wrong: Part[];
}

export const nothingHeard = (analysis: Analysis): boolean => analysis.heard.length === 0;

export function columnsOf(
  outline: ExpectedSyllable[], analysis: Analysis | null, reference: Analysis | null = null,
): Column[] {
  const model = reference && !nothingHeard(reference) ? reference.target : [];
  if (!analysis) {
    return outline.map((one, position) => ({
      position, target: one, tone: usualTone(one), expected: one.expected, said: null,
      reference: model[position] ?? null, wrong: [],
    }));
  }
  const silent = nothingHeard(analysis);
  return analysis.pairs.map((pair) => {
    const target = pair.target === null ? null : analysis.target[pair.target]!;
    return {
      position: pair.target,
      target,
      tone: target && target.melody.tone,
      expected: target && target.melody.expected,
      said: silent || pair.heard === null ? null : target,
      reference: pair.target === null ? null : model[pair.target] ?? null,
      heard: silent ? undefined : pair.heard === null ? null : analysis.heard[pair.heard]!,
      wrong: pair.wrong,
    };
  });
}

export type Unit = "syllable" | "word";

/** Where a column's syllable, or the whole word around it, is in the learner's recording. */
export const saidAt = (columns: Column[], index: number, unit: Unit): Stretch | null =>
  stretchOf(columns, index, unit, (one) => one.said);

/** The same in the recording of the reference voice. */
export const referenceAt = (columns: Column[], index: number, unit: Unit): Stretch | null =>
  stretchOf(columns, index, unit, (one) => one.reference);

export interface Stretch {
  start: number;
  end: number;
}

function stretchOf(
  columns: Column[], index: number, unit: Unit, of: (column: Column) => TargetSyllable | null,
): Stretch | null {
  const chosen = columns[index];
  if (!chosen?.target) return null;
  const wanted = unit === "word" ? wordAround(columns, chosen) : [chosen];
  const found = wanted.map(of).filter((one) => one !== null);
  return found.length ? { start: found[0]!.start, end: found.at(-1)!.end } : null;
}

export const wordAround = (columns: Column[], column: Column): Column[] =>
  columns.filter((one) => one.target && one.target.word === column.target?.word);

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

/** One scale for a phrase, all attempts and the reference, so that curves can be compared by eye. */
export function scaleOf(
  outline: ExpectedSyllable[], attempts: Attempt[], reference: Analysis | null = null,
): [number, number] {
  const analyses = [...attempts.map((one) => one.analysis), ...(reference ? [reference] : [])];
  const shapes = [
    ...outline.map((one) => one.expected),
    ...analyses.flatMap(({ target }) => target.map((one) => one.melody.expected)),
  ];
  const said = analyses.flatMap(({ target }) =>
    target.flatMap((one) => one.melody.said.points ?? []));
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
