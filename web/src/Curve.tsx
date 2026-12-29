import type { Points, Shape, Tone } from "./analysis";

interface Props {
  tone: Tone;
  expected: Shape;
  said?: Points | null;
  reference?: Points | null;
  before?: Points | null;
  scale: [number, number];
}

/** The usual shape of a tone as a band, over it the reference voice, and over both what was said. Stretched to the box it is in. */
export function Curve({ tone, expected, said, reference, before, scale }: Props) {
  const y = (semitones: number) => (100 * (scale[1] - semitones)) / (scale[1] - scale[0]);
  return (
    <svg className={`curve tone-${tone}`} viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden>
      <path className="middle" d={`M0 ${y(0)}H100`} />
      <path className="band" d={band(expected, y)} />
      {reference && <path className="reference" d={line(reference, y)} />}
      {before && <path className="before" d={line(before, y)} />}
      {said && <path className="said" d={line(said, y)} />}
    </svg>
  );
}

const x = (at: number, count: number) => ((100 * at) / (count - 1)).toFixed(1);

function line(points: Points, y: (semitones: number) => number): string {
  let path = "";
  let broken = true;
  points.forEach((point, at) => {
    if (point !== null) path += `${broken ? "M" : "L"}${x(at, points.length)} ${y(point).toFixed(1)}`;
    broken = point === null;
  });
  return path;
}

function band({ points, spread }: Shape, y: (semitones: number) => number): string {
  const edge = (side: 1 | -1) => points.map((point, at) =>
    `${x(at, points.length)} ${y(point + side * spread[at]!).toFixed(1)}`);
  return `M${edge(1).join("L")}L${edge(-1).reverse().join("L")}Z`;
}
