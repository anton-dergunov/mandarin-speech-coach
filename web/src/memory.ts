/** Kept in this browser. Without storage, as in some private windows, only until the page closes. */
export function remembered(key: "voice" | "side"): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

export function remember(key: "voice" | "side", value: string | null): void {
  try {
    if (value) localStorage.setItem(key, value);
    else localStorage.removeItem(key);
  } catch {
    // It still holds for this visit.
  }
}
