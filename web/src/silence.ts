/** Notices that somebody spoke and then stopped, from the loudness alone. */

const SILENT_SECONDS = 2;
/** The click of the key or the button that started the recording. */
const IGNORED_SECONDS = 0.25;
/** Shorter noises are no speech. */
const SPEECH_SECONDS = 0.2;
/** Speech must stand out from the room by so many decibels, else only the hand stops it. */
const CONTRAST = 12;
/** Some microphones give pure silence at first; no room is that quiet. */
const QUIETEST = -65;

export class EndOfSpeech {
  private heard: { decibels: number; seconds: number }[] = [];
  private last = 0;

  /** `level` is the root mean square, 0 to 1. True once speech has been over for two seconds. */
  hear(level: number, now: number): boolean {
    const seconds = now - this.last;
    this.last = now;
    if (now < IGNORED_SECONDS) return false;
    const decibels = Math.max(20 * Math.log10(level || 1e-9), QUIETEST);
    const before = this.heard.at(-1)?.decibels ?? decibels;
    this.heard.push({ decibels: (before + decibels) / 2, seconds });

    // Judged anew each time: who speaks at once is known to be loud only when silence follows.
    const all = this.heard.map((one) => one.decibels);
    const [quietest, loudest] = [Math.min(...all), Math.max(...all)];
    if (loudest - quietest < CONTRAST) return false;
    const isSpeech = (one: { decibels: number }) => one.decibels > (quietest + loudest) / 2;
    const end = this.heard.findLastIndex(isSpeech) + 1;
    return lengthOf(this.heard.slice(end)) >= SILENT_SECONDS
      && lengthOf(this.heard.filter(isSpeech)) >= SPEECH_SECONDS;
  }
}

const lengthOf = (parts: { seconds: number }[]): number =>
  parts.reduce((sum, one) => sum + one.seconds, 0);
