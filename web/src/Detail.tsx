import { Fragment } from "react";
import type { Points, SpokenSyllable } from "./analysis";
import { Character, Letters, Marked, Pinyin } from "./Columns";
import { Contour } from "./Contour";
import { Curve } from "./Curve";
import type { Column, Unit } from "./comparison";
import { HOW_IT_SOUNDS, usualTone } from "./pinyin";

interface Props {
  column: Column;
  /** The same syllable one attempt before. */
  before: Points | null;
  scale: [number, number];
  /** What the two ▶ play. Null where the syllable is a word of its own. */
  unit: Unit | null;
  onUnit(unit: Unit): void;
  onPlay?: () => void;
  onPlayReference?: () => void;
  onStep(by: 1 | -1): void;
  onClose?(): void;
}

/** One syllable: its sound, its tone, its curve. */
export function Detail(props: Props) {
  const { column, before, scale, unit, onUnit, onPlay, onPlayReference, onStep, onClose } = props;
  const { target, heard, said, reference, tone, expected } = column;
  const shown = target ?? heard;
  if (!shown) return null;
  const curve = said?.melody.said;
  const model = reference?.melody.said.points;
  return (
    <section className="detail" aria-label="One syllable">
      <h2><Pinyin syllable={shown} /> <Character of={shown} /></h2>
      {target ? <Comparison column={column} target={target} /> : <p>Heard in addition to the phrase.</p>}
      {target?.reason && (
        <p className="why">
          {usualTone(target) !== target.tone && <>Dictionary: <Contour tone={target.tone} /> · </>}
          {target.reason}
        </p>
      )}
      {reference && reference.melody.tone !== tone && (
        <p className="why other-tone">
          The reference is closer to <Contour tone={reference.melody.tone} /> here, which is right too.
        </p>
      )}
      {tone && expected && (
        <figure>
          <div className="figure">
            <Curve tone={tone} expected={expected} said={curve?.points} reference={model}
              before={before} scale={scale} />
            {curve?.reason && <span className="no-curve">no curve: {curve.reason}</span>}
          </div>
          <figcaption className={`tone-${tone}`}>
            {curve?.points && <span className="key-said">you</span>}
            {model && <span className="key-reference">reference</span>}
            {before && <span className="key-before">you, one attempt before</span>}
            <span className="key-band">usual for native speakers</span>
          </figcaption>
        </figure>
      )}
      {heard !== undefined && <p className="caption">The model can mishear. Compare by ear.</p>}
      <div className="actions">
        {onPlay && <button className="button" onClick={onPlay}>▶ You</button>}
        {onPlayReference && <button className="button" onClick={onPlayReference}>▶ Reference</button>}
      </div>
      <div className="actions">
        {unit && (
          <div className="units" role="group" aria-label="What to play">
            {(["syllable", "word"] as const).map((one) => (
              <button key={one} aria-pressed={one === unit} onClick={() => onUnit(one)}>{one}</button>
            ))}
          </div>
        )}
        <button className="button round push" aria-label="Syllable before" onClick={() => onStep(-1)}>‹</button>
        <button className="button round" aria-label="Next syllable" onClick={() => onStep(1)}>›</button>
        {onClose && <button className="button round" aria-label="Close" onClick={onClose}>✕</button>}
      </div>
    </section>
  );
}

/** What to say beside what was heard: the sound, then the tone. */
function Comparison({ column: { heard, wrong }, target }: { column: Column; target: SpokenSyllable }) {
  const wrongTone = wrong.includes("tone");
  const wrongSound = wrong.some((part) => part !== "tone");
  return (
    <table>
      <thead>
        <tr><td /><th scope="col">Say</th>{heard !== undefined && <th scope="col">Heard</th>}</tr>
      </thead>
      <tbody>
        <tr>
          <th scope="row">Sound</th>
          <td><span className="letters"><Letters parts={spelled(target)} wrong={[]} /></span></td>
          {heard ? (
            <td>
              <span className="letters"><Letters parts={spelled(heard)} wrong={wrong} /></span>
              {!wrongSound && <Tick />}
            </td>
          ) : heard === null && <td rowSpan={2}><mark>not heard</mark></td>}
        </tr>
        <tr>
          <th scope="row">Tone</th>
          <td>
            {target.spoken.map((tone, at) => (
              <Fragment key={tone}>{at > 0 && " or "}<Contour tone={tone} /></Fragment>
            ))}
            <span className="how">{HOW_IT_SOUNDS[usualTone(target)]}</span>
          </td>
          {heard && (
            <td>
              <Marked when={wrongTone}><Contour tone={usualTone(heard)} /></Marked>
              {!wrongTone && <Tick />}
              <span className="how">{HOW_IT_SOUNDS[usualTone(heard)]}</span>
            </td>
          )}
        </tr>
      </tbody>
    </table>
  );
}

const Tick = () => <span className="tick" role="img" aria-label="as expected">✓</span>;

/** Without the tone, cut before the final: `q`, `i`. */
function spelled({ pinyin, initial }: SpokenSyllable): [string, string] {
  const letters = pinyin.slice(0, -1);
  const length = letters.startsWith(initial) ? initial.length : 0;
  return [letters.slice(0, length), letters.slice(length)];
}
