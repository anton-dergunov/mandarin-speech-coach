import { type ReactNode, useRef } from "react";

interface Props {
  /** What the button shows, and what it is called if that is a picture. */
  sign: ReactNode;
  name?: string;
  disabled: boolean;
  /** Buttons. `close` belongs into what they do. */
  children(close: () => void): ReactNode;
}

/** A button that opens a list below it. */
export function Menu({ sign, name, disabled, children }: Props) {
  const box = useRef<HTMLDetailsElement>(null);
  return (
    <details className="choices" ref={box} inert={disabled}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
      }}>
      <summary className={name ? "button round" : "button"} aria-label={name}>{sign}</summary>
      {/* Safari gives a clicked button no focus. The list takes it, or it would close too early. */}
      <div className="menu" tabIndex={-1}>{children(() => {
        box.current!.open = false;
      })}</div>
    </details>
  );
}
