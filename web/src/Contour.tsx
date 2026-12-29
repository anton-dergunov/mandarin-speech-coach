import type { Tone } from "./analysis";
import { toneName } from "./pinyin";

/** Chao's pitch values on five levels, 55, 35, 214 and 51, as Acervo draws them. */
const LINES: Record<Exclude<Tone, 5>, string> = {
  1: "M3 2H21",
  2: "M3 9L21 2",
  3: "M3 12.5Q8 17.6 11.5 15.6T21 5.5",
  4: "M3 2L21 16",
};

/** How the voice moves in a tone, as a small line, with the number of the tone. A dot is neutral. */
export function Contour({ tone }: { tone: Tone }) {
  return (
    <span className={`contour tone-${tone}`} role="img" aria-label={toneName(tone)}>
      <svg viewBox="0 0 24 18">
        {tone === 5 ? <circle cx="12" cy="9" r="2.4" /> : <path d={LINES[tone]} />}
      </svg>
      {tone !== 5 && <small>{tone}</small>}
    </span>
  );
}
