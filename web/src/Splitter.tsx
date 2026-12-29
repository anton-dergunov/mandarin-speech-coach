import { type KeyboardEvent, type PointerEvent, useRef, useState } from "react";
import { remember, remembered } from "./memory";

const USUAL = 372;
/** Both sides stay readable. */
const NARROWEST = 320;
const REST = 560;
const STEP = 32;

/** The width of the side column, in a page of this width. */
export function useSide(page: number): { width: number; most: number; resize(width: number): void } {
  const [wanted, setWanted] = useState(() => Number(remembered("side")) || USUAL);
  const most = Math.max(NARROWEST, page - REST);
  const within = (width: number) => Math.round(Math.min(most, Math.max(NARROWEST, width)));
  return {
    // A narrower window limits it, but does not change the wish.
    width: within(wanted),
    most,
    resize(width) {
      const next = within(width);
      setWanted(next);
      remember("side", next === USUAL ? null : String(next));
    },
  };
}

/** Between the phrase and the side column. Drag it, or use the arrow keys. Twice: the usual width. */
export function Splitter({ width, most, resize }: ReturnType<typeof useSide>) {
  const grabbed = useRef<number>(null);
  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (event.button !== 0) return;
    grabbed.current = event.clientX + width;
    event.currentTarget.setPointerCapture(event.pointerId);
  };
  const onKeyDown = (event: KeyboardEvent) => {
    const by = { ArrowLeft: STEP, ArrowRight: -STEP }[event.key];
    if (!by) return;
    event.stopPropagation(); // elsewhere these keys go from syllable to syllable
    event.preventDefault();
    resize(width + by);
  };
  const release = () => {
    grabbed.current = null;
  };
  return (
    <div className="splitter" role="separator" tabIndex={0} aria-label="Width of the side column"
      aria-orientation="vertical" aria-valuenow={width} aria-valuemin={NARROWEST} aria-valuemax={most}
      onPointerDown={onPointerDown} onPointerUp={release} onPointerCancel={release}
      onPointerMove={(event) => grabbed.current !== null && resize(grabbed.current - event.clientX)}
      onDoubleClick={() => resize(USUAL)} onKeyDown={onKeyDown} />
  );
}
