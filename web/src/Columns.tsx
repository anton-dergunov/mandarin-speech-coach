import type { ReactNode } from "react";
import type { Part, SpokenSyllable } from "./analysis";
import { Contour } from "./Contour";
import { Curve } from "./Curve";
import { type Column, inRows, rowLength } from "./comparison";
import { parts, usualTone, withToneMark, writtenTone } from "./pinyin";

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
              onClick={() => onSelect(index)}>
              <Target column={column} />
              <span className="figure">
                {column.tone && column.expected && (
                  <Curve tone={column.tone} expected={column.expected} scale={scale}
                    said={column.said?.melody.said.points}
                    reference={column.reference?.melody.said.points} />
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
      <Contour tone={usualTone(target)} />
      <Pinyin syllable={target} />
      <Character of={target} />
      <span className="change"><Change of={target} /></span>
    </span>
  );
}

/** From the tone of the dictionary to the one that is spoken, where they differ. */
function Change({ of }: { of: SpokenSyllable }) {
  const usual = usualTone(of);
  const written = writtenTone(of);
  if (usual === written) return null;
  return <><Contour tone={written} />→<Contour tone={usual} /></>;
}

/** What was heard. Yellow is on the letters for a wrong sound, and on the contour for a wrong tone. */
function Heard({ column: { target, heard, wrong } }: { column: Column }) {
  if (!heard) return <span className="heard"><mark className="note">missing</mark></span>;
  const tone = usualTone(heard);
  return (
    <span className="heard">
      <Marked when={!target || wrong.includes("tone")}><Contour tone={tone} /></Marked>
      <span className={`pinyin tone-${tone}`}>
        {target ? <Letters parts={parts(heard)} wrong={wrong} />
          : <mark>{withToneMark(heard.written)}</mark>}
      </span>
      <Character of={heard} />
    </span>
  );
}

/** Initial and final, with the one marked that differs. */
function Letters({ parts: [initial, final], wrong }: { parts: [string, string]; wrong: Part[] }) {
  const [first, second] = [wrong.includes("initial"), wrong.includes("final")];
  // `yi` for `ni`: without an initial there is no letter to mark, so mark the whole syllable.
  if (first && (second || !initial)) return <mark>{initial + final}</mark>;
  return <><Marked when={first}>{initial}</Marked><Marked when={second}>{final}</Marked></>;
}

export const Marked = ({ when, children }: { when: boolean; children: ReactNode }) =>
  when ? <mark>{children}</mark> : children;

export function Pinyin({ syllable }: { syllable: SpokenSyllable }) {
  return (
    <span className={`pinyin tone-${usualTone(syllable)}`}>{withToneMark(syllable.written)}</span>
  );
}

export function Character({ of }: { of: SpokenSyllable }) {
  return <span className="character" lang="zh-Hans">{of.character}</span>;
}
