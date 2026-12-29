/** More of the recording on each side of a syllable, in seconds, and the length of its soft edges. */
const MARGIN = 0.03;
const EDGE = 0.015;
/** Between yours and theirs. */
const PAUSE = 0.3;
const RATE = 48_000;
/** Loudness is measured in steps of this many seconds. */
const STEP = 0.02;
/** Of speech, as a root mean square: 20 decibels below the loudest possible. */
const LOUDNESS = 0.1;
/** A recording of mere noise should not become a loud one. */
const MOST_GAIN = 10;
const HIGHEST_PEAK = 0.98;
/** What is this much quieter than the loudest moment, as power, is a pause: 12 decibels. */
const PAUSE_BELOW = 10 ** 1.2;
/** And this much, 40 decibels, is nothing to wait for. */
const QUIET_BELOW = 10 ** 4;

/** A recording, or what is in it between two moments. */
export interface Part {
  recording: Blob;
  start?: number;
  end?: number;
  /** 1 is as loud as every other sound. */
  volume?: number;
}

export interface Player {
  /** Makes a whole recording ready, so that it starts at once. */
  prepare(recording: Blob): Promise<void>;
  /** One part after another, equally loud but for their volume. Stops what is playing. Slower keeps the pitch. */
  play(parts: Part[], speed?: number): Promise<void>;
  stop(): void;
}

/**
 * Several parts are joined to one sound before they play: a phone allows one sound for each tap.
 * An audio element plays it, because only that can go slower without a lower voice.
 */
export function createPlayer(): Player {
  const decoded = new WeakMap<Blob, Promise<Float32Array>>();
  let element: HTMLAudioElement | undefined;
  let turn = 0;

  const samplesOf = (recording: Blob) => {
    let samples = decoded.get(recording);
    if (!samples) {
      samples = decode(recording);
      decoded.set(recording, samples);
      samples.catch(() => decoded.delete(recording));
    }
    return samples;
  };
  const stop = () => {
    turn += 1;
    element?.pause();
  };
  return {
    stop,
    async prepare(recording) {
      await samplesOf(recording);
    },
    async play(parts, speed = 1) {
      stop();
      const mine = turn;
      const samples = await Promise.all(parts.map((one) => samplesOf(one.recording)));
      if (mine !== turn) return; // something else was asked for meanwhile
      const sound = joined(parts.map((one, at) => {
        const part = cut(samples[at]!, RATE, one.start ?? beginning(samples[at]!, RATE), one.end);
        return part.map((height) => height * (one.volume ?? 1));
      }), RATE);
      if (!sound.length) return;

      element ??= new Audio();
      URL.revokeObjectURL(element.src);
      element.src = URL.createObjectURL(wav(sound, RATE));
      element.preservesPitch = true;
      // A new source starts at the default speed.
      element.defaultPlaybackRate = speed;
      element.playbackRate = speed;
      try {
        await element.play();
      } catch (error) {
        if (mine === turn) throw error; // otherwise it was only interrupted
      }
    },
  };
}

async function decode(recording: Blob): Promise<Float32Array> {
  const context = new OfflineAudioContext(1, 1, RATE);
  const buffer = await context.decodeAudioData(await recording.arrayBuffer());
  return levelled(buffer.getChannelData(0), RATE);
}

/**
 * A microphone is usually much quieter than a reference voice, and louder sounds better.
 * Pauses do not count. With the noise of a room in them they would make the speech too loud.
 */
export function levelled(samples: Float32Array, rate: number): Float32Array {
  const peak = samples.reduce((most, one) => Math.max(most, Math.abs(one)), 0);
  if (!peak) return samples;
  const steps = powers(samples, rate);
  const loudest = Math.max(...steps);
  const speech = steps.filter((one) => one > loudest / PAUSE_BELOW);
  const loudness = Math.sqrt(speech.reduce((sum, one) => sum + one, 0) / speech.length);
  const gain = Math.min(LOUDNESS / loudness, HIGHEST_PEAK / peak, MOST_GAIN);
  return samples.map((one) => one * gain);
}

/** The second in which a recording is no longer quiet. */
export function beginning(samples: Float32Array, rate: number): number {
  const steps = powers(samples, rate);
  const loudest = Math.max(...steps);
  return Math.max(0, steps.findIndex((one) => one > loudest / QUIET_BELOW)) * STEP;
}

/** The mean power of every step. */
function powers(samples: Float32Array, rate: number): number[] {
  const step = Math.round(rate * STEP);
  const all: number[] = [];
  for (let from = 0; from < samples.length; from += step) {
    const part = samples.subarray(from, from + step);
    all.push(part.reduce((sum, one) => sum + one * one, 0) / part.length);
  }
  return all;
}

/** With soft edges. Empty if there is nothing between the two moments. */
export function cut(samples: Float32Array, rate: number, start?: number, end?: number): Float32Array {
  const from = start === undefined ? 0 : Math.max(0, Math.round((start - MARGIN) * rate));
  const to = end === undefined ? samples.length : Math.round((end + MARGIN) * rate);
  const part = samples.slice(from, to);
  const edge = Math.round(EDGE * rate);
  if (part.length <= 2 * edge) return new Float32Array();
  for (let at = 0; at < edge; at += 1) {
    part[at]! *= at / edge;
    part[part.length - 1 - at]! *= at / edge;
  }
  return part;
}

/** One after another, with a pause between them. */
export function joined(parts: Float32Array[], rate: number): Float32Array {
  const some = parts.filter((one) => one.length);
  const pause = Math.round(PAUSE * rate);
  const length = some.reduce((sum, one) => sum + one.length + pause, -pause);
  const all = new Float32Array(Math.max(0, length));
  let at = 0;
  for (const one of some) {
    all.set(one, at);
    at += one.length + pause;
  }
  return all;
}

/** A file of 16 bits and one channel. */
function wav(samples: Float32Array, rate: number): Blob {
  const file = new DataView(new ArrayBuffer(44 + 2 * samples.length));
  const text = (at: number, letters: string) =>
    [...letters].forEach((one, index) => file.setUint8(at + index, one.charCodeAt(0)));
  text(0, "RIFF");
  file.setUint32(4, 36 + 2 * samples.length, true);
  text(8, "WAVEfmt ");
  file.setUint32(16, 16, true);
  file.setUint16(20, 1, true);
  file.setUint16(22, 1, true);
  file.setUint32(24, rate, true);
  file.setUint32(28, 2 * rate, true);
  file.setUint16(32, 2, true);
  file.setUint16(34, 16, true);
  text(36, "data");
  file.setUint32(40, 2 * samples.length, true);
  samples.forEach((one, at) =>
    file.setInt16(44 + 2 * at, 32_767 * Math.max(-1, Math.min(1, one)), true));
  return new Blob([file.buffer], { type: "audio/wav" });
}
