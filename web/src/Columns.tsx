import type { SpokenSyllable } from "./analysis";
import { Curve } from "./Curve";
import { type Column, inRows, rowLength } from "./comparison";
import { parts, usualTone, withToneMark } from "./pinyin";

interface Props {
  columns: Column[];
  scale: [number, number];
  width: number;
  selected: number | null;
  onSelect(index: number): void;
}

export function Columns({ columns, scale, width, selected, onSelect }: Props) {
  const length = rowLength(columns.length, width);
  const numbered = columns.map((column, index) => ({ column, index }));
  return (
    <div className={columns.length > 9 ? "rows long" : "rows"}>
      {inRows(numbered, length).map((row) => (
        <div className="row" key={row[0]!.index} style={{ "--columns": length }}>
          {row.map(({ column, index }) => (
            <button key={index} className="column" aria-pressed={index === selected}
              disabled={column.heard === undefined} onClick={() => onSelect(index)}>
              <Target column={column} />
              <span className="figure">
                {column.tone && column.expected && (
                  <Curve tone={column.tone} expected={column.expected} scale={scale}
                    said={column.said?.melody.said.points} />
                )}
                {column.said?.melody.said.reason && (
                  <span className="no-curve">{column.said.melody.said.reason}</span>
                )}
              </span>
              {column.heard !== undefined && <Heard column={column} />}
            </button>
          ))}
        </div>
      ))}
    </div>
  );
}

function Target({ column: { target } }: { column: Column }) {
  if (!target) return <span className="target"><span className="note">added</span></span>;
  return (
    <span className="target">
      <Pinyin syllable={target} />
      <Character of={target} />
      <span className="change">{change(target)}</span>
    </span>
  );
}

/** `3→2` where the tone as spoken is not that of the dictionary. */
export function change(syllable: SpokenSyllable): string {
  const usual = usualTone(syllable);
  return usual === syllable.tone ? "" : `${syllable.tone}→${usual === 5 ? "neutral" : usual}`;
}

function Heard({ column }: { column: Column }) {
  const { heard } = column;
  return (
    <span className="heard">
      {heard ? <><Marked column={column} heard={heard} /><Character of={heard} /></>
        : <mark className="note">missing</mark>}
    </span>
  );
}

/** What was heard, with the part marked that differs. A tone belongs to the whole syllable. */
function Marked({ column: { target, wrong }, heard }: { column: Column; heard: SpokenSyllable }) {
  const [initial, final] = parts(heard);
  const tone = `pinyin tone-${usualTone(heard)}`;
  const partly = target && !wrong.includes("tone") && wrong.length === 1;
  if (target && !wrong.length) return <Pinyin syllable={heard} />;
  if (partly && wrong[0] === "initial" && initial) {
    return <span className={tone}><mark>{initial}</mark>{final}</span>;
  }
  if (partly && wrong[0] === "final") {
    return <span className={tone}>{initial}<mark>{final}</mark></span>;
  }
  return <span className={tone}><mark>{initial + final}</mark></span>;
}

export function Pinyin({ syllable }: { syllable: SpokenSyllable }) {
  return (
    <span className={`pinyin tone-${usualTone(syllable)}`}>{withToneMark(syllable.pinyin)}</span>
  );
}

export function Character({ of }: { of: SpokenSyllable }) {
  return <span className="character" lang="zh-Hans">{of.character}</span>;
}
