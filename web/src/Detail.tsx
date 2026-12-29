import type { ReactNode } from "react";
import type { Points, SpokenSyllable } from "./analysis";
import { Character, Pinyin } from "./Columns";
import { Curve } from "./Curve";
import type { Column } from "./comparison";
import { HOW_IT_SOUNDS, toneName, usualTone, withToneMark } from "./pinyin";

interface Props {
  column: Column;
  /** The same syllable one attempt before. */
  before: Points | null;
  scale: [number, number];
  onPlay(): void;
  onStep(by: 1 | -1): void;
  onClose?(): void;
}

/** One syllable: its sound, its tone, its curve. */
export function Detail({ column, before, scale, onPlay, onStep, onClose }: Props) {
  const { target, heard, said } = column;
  const shown = target ?? heard;
  if (!shown) return null;
  const curve = said?.melody.said;
  return (
    <section className="detail" aria-label="One syllable">
      <h2><Pinyin syllable={shown} /> <Character of={shown} /></h2>
      {target ? (
        <dl>
          <dt>Sound</dt>
          <dd>{sound(column, target)}</dd>
          <dt>Tone</dt>
          <dd>{tone(column, target)}</dd>
        </dl>
      ) : <p>Heard in addition to the phrase.</p>}
      {said && curve && (
        <figure>
          <div className="figure">
            <Curve tone={said.melody.tone} expected={said.melody.expected} said={curve.points}
              before={before} scale={scale} />
            {curve.reason && <span className="no-curve">no curve: {curve.reason}</span>}
          </div>
          <figcaption className={`tone-${said.melody.tone}`}>
            {curve.points && <span className="key-said">you</span>}
            {before && <span className="key-before">you, one attempt before</span>}
            <span className="key-band">usual for native speakers</span>
          </figcaption>
        </figure>
      )}
      <p className="caption">The model can mishear, tones above all. Compare by ear, and with the curve.</p>
      <div className="actions">
        {said && <button className="button" onClick={onPlay}>▶ This syllable</button>}
        <button className="button round push" aria-label="Syllable before" onClick={() => onStep(-1)}>‹</button>
        <button className="button round" aria-label="Next syllable" onClick={() => onStep(1)}>›</button>
        {onClose && <button className="button round" aria-label="Close" onClick={onClose}>✕</button>}
      </div>
    </section>
  );
}

function sound({ heard, wrong }: Column, target: SpokenSyllable): ReactNode {
  if (!heard) return "Not heard.";
  const [initial, final] = [wrong.includes("initial"), wrong.includes("final")];
  if (!initial && !final) return "Heard as expected.";
  const [wanted, got] = [spelled(target), spelled(heard)];
  // `yi` for `ni`: without an initial there is no letter to name, so name the whole syllable.
  const at = initial && final ? null : initial ? 0 : 1;
  const [there, here] = at === null || !wanted[at] || !got[at]
    ? [got.join(""), wanted.join("")] : [got[at], wanted[at]];
  return <>Heard <mark>{there}</mark> in place of <b>{here}</b>.</>;
}

/** Without the tone, cut before the final: `q`, `i`. */
function spelled({ pinyin, initial }: SpokenSyllable): [string, string] {
  const letters = pinyin.slice(0, -1);
  const length = letters.startsWith(initial) ? initial.length : 0;
  return [letters.slice(0, length), letters.slice(length)];
}

function tone({ heard, wrong }: Column, target: SpokenSyllable): ReactNode {
  const usual = usualTone(target);
  return (
    <>
      {heard && (wrong.includes("tone")
        ? <>Heard <mark>{withToneMark(heard.pinyin)}</mark>, {toneName(usualTone(heard))}: {HOW_IT_SOUNDS[usualTone(heard)]}. </>
        : "Heard as expected. ")}
      <span className="expected">
        Expected: {target.spoken.map(toneName).join(" or ")}, {HOW_IT_SOUNDS[usual]}.
        {target.reason && ` In the dictionary it is ${toneName(target.tone)}; here: ${target.reason}.`}
      </span>
    </>
  );
}
