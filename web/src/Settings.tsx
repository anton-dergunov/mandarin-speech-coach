import type { Voice } from "./coach";
import { Menu } from "./Menu";

interface Props {
  voices: Voice[];
  /** Null: the best one that can speak. */
  chosen: string | null;
  disabled: boolean;
  onChoose(voice: string | null): void;
}

/** Which voice says the phrases. */
export function Settings({ voices, chosen, disabled, onChoose }: Props) {
  const best = voices[0];
  const local = voices.find((one) => one.runs === "local");
  return (
    <Menu sign={<Speaker />} name="Voice" disabled={disabled}>
      {(close) => {
        const choice = (id: string | null, name: string, about: string) => (
          <button key={id ?? ""} className="voice" aria-pressed={id === chosen} onClick={() => {
            onChoose(id);
            close();
          }}>{name}<small>{about}</small></button>
        );
        return (
          <>
            <h3>Reference voice</h3>
            {choice(null, "Automatic", best && local && best !== local
              ? `${best.name}. Without Google: ${local.name}` : "the best one")}
            {voices.map((one) => choice(one.id, `${one.name}, ${one.speaker}`,
              (one.runs === "local" ? "on this computer" : "Google: the text of the phrase is sent")
              + (one.speaks_new_phrases ? "" : " · not set up")))}
          </>
        );
      }}
    </Menu>
  );
}

const KEY = "voice";

/** Kept in this browser. Without storage, as in some private windows, only until the page closes. */
export const rememberedVoice = (): string | null => {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
};

export const rememberVoice = (voice: string | null): void => {
  try {
    if (voice) localStorage.setItem(KEY, voice);
    else localStorage.removeItem(KEY);
  } catch {
    // It still holds for this visit.
  }
};

const Speaker = () => (
  <svg viewBox="0 0 24 24" aria-hidden><path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11" /></svg>
);
