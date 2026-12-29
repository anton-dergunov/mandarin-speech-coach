/** More of the recording on each side of a syllable, in seconds, and the length of its soft edges. */
const MARGIN = 0.03;
const EDGE = 0.015;

export interface Player {
  /** The whole recording, or the part between two moments. Stops what is playing. */
  play(recording: Blob, start?: number, end?: number): Promise<void>;
  stop(): void;
}

export function createPlayer(): Player {
  const decoded = new WeakMap<Blob, Promise<AudioBuffer>>();
  let context: AudioContext | undefined;
  let playing: AudioBufferSourceNode | undefined;
  let turn = 0;

  const stop = () => {
    turn += 1;
    playing?.stop();
    playing = undefined;
  };
  return {
    stop,
    async play(recording, start, end) {
      stop();
      const mine = turn;
      context ??= new AudioContext();
      const audio = context;
      await audio.resume();
      let sound = decoded.get(recording);
      if (!sound) {
        sound = recording.arrayBuffer().then((data) => audio.decodeAudioData(data));
        decoded.set(recording, sound);
      }
      const buffer = await sound;
      if (mine !== turn) return; // something else was asked for meanwhile

      const from = Math.max(0, (start ?? 0) - (start === undefined ? 0 : MARGIN));
      const length = Math.min(buffer.duration, end === undefined ? Infinity : end + MARGIN) - from;
      if (length <= 2 * EDGE) return;
      const source = audio.createBufferSource();
      const volume = audio.createGain();
      source.buffer = buffer;
      source.connect(volume).connect(audio.destination);
      const now = audio.currentTime;
      volume.gain.setValueAtTime(0, now);
      volume.gain.linearRampToValueAtTime(1, now + EDGE);
      volume.gain.setValueAtTime(1, now + length - EDGE);
      volume.gain.linearRampToValueAtTime(0, now + length);
      source.start(now, from, length);
      playing = source;
    },
  };
}
