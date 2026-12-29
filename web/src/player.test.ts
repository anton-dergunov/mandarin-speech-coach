import { afterEach, expect, it, vi } from "vitest";
import { createPlayer, cut, joined, levelled } from "./player";

const RATE = 48_000;
const sound = (seconds: number, height: number) =>
  Float32Array.from({ length: seconds * RATE }, (_, at) => height * Math.sin(at / 20));
const peak = (samples: Float32Array) => samples.reduce((most, one) => Math.max(most, Math.abs(one)), 0);

afterEach(() => vi.unstubAllGlobals());

it("cuts a syllable with a little around it and soft edges", () => {
  const part = cut(new Float32Array(2 * RATE).fill(1), RATE, 0.5, 0.8);

  expect(part.length / RATE).toBeCloseTo(0.36);
  expect([part[0], part.at(-1)]).toEqual([0, 0]);
  expect(part[part.length / 2]).toBe(1);
});

it("cuts what is there when a syllable reaches over the end, and nothing beyond it", () => {
  const samples = new Float32Array(RATE).fill(1);

  expect(cut(samples, RATE, 0.9, 1.4).length / RATE).toBeCloseTo(0.13);
  expect(cut(samples, RATE, 3, 4)).toHaveLength(0);
});

it("does not change the recording that it cuts from", () => {
  const samples = new Float32Array(RATE).fill(1);
  cut(samples, RATE);
  expect(samples[0]).toBe(1);
});

it("puts a pause between two parts, and none around a single one", () => {
  const [one, two] = [new Float32Array(100).fill(1), new Float32Array(50).fill(2)];

  const both = joined([one, two], 1000);

  expect(both).toHaveLength(100 + 300 + 50);
  expect([both[99], both[100], both[399], both[400]]).toEqual([1, 0, 0, 2]);
  expect(joined([one, new Float32Array()], 1000)).toHaveLength(100);
  expect(joined([], 1000)).toHaveLength(0);
});

it("makes a quiet microphone as loud as a loud voice, whatever the pauses", () => {
  const quiet = levelled(joined([sound(0.5, 0.03), sound(0.5, 0.03)], RATE), RATE);
  const loud = levelled(sound(1, 0.8), RATE);

  expect(peak(quiet)).toBeCloseTo(peak(loud), 1);
});

it("does not blow up noise, nor cut off a peak", () => {
  expect(peak(levelled(sound(1, 0.001), RATE))).toBeLessThan(0.011);
  const click = sound(1, 0.01);
  click[1000] = 0.5;
  expect(peak(levelled(click, RATE))).toBeLessThan(1);
  expect(peak(levelled(new Float32Array(RATE), RATE))).toBe(0);
});

/** The browser's part: every recording is one second long. */
function browser() {
  const elements: FakeAudio[] = [];
  class FakeAudio {
    src = "";
    preservesPitch = false;
    playbackRate = 1;
    defaultPlaybackRate = 1;
    play = vi.fn(async () => {});
    pause = vi.fn();
    constructor() {
      elements.push(this);
    }
  }
  const made: Blob[] = [];
  vi.stubGlobal("Audio", FakeAudio);
  vi.stubGlobal("OfflineAudioContext", class {
    decodeAudioData = async () => ({ getChannelData: () => sound(1, 0.1) });
  });
  vi.stubGlobal("URL", {
    createObjectURL: (file: Blob) => `blob:${made.push(file)}`, revokeObjectURL: () => {},
  });
  const seconds = () => (made.at(-1)!.size - 44) / 2 / RATE;
  return { elements, made, seconds };
}

it("plays yours and theirs as one sound, slower without a lower voice", async () => {
  const { elements, made, seconds } = browser();
  const player = createPlayer();

  await player.play([
    { recording: new Blob(["mine"]), start: 0.2, end: 0.4 },
    { recording: new Blob(["theirs"]), start: 0.1, end: 0.5 },
  ], 0.5);

  expect(made).toHaveLength(1);
  expect(seconds()).toBeCloseTo(0.26 + 0.3 + 0.46);
  expect(elements).toHaveLength(1);
  expect(elements[0]).toMatchObject({ playbackRate: 0.5, preservesPitch: true });
  expect(elements[0]!.play).toHaveBeenCalledTimes(1);
});

it("plays only the last of two wishes", async () => {
  const { made, seconds } = browser();
  const player = createPlayer();

  const first = player.play([{ recording: new Blob(["one"]) }]);
  const second = player.play([{ recording: new Blob(["two"]), start: 0.2, end: 0.4 }]);
  await Promise.all([first, second]);

  expect(made).toHaveLength(1);
  expect(seconds()).toBeCloseTo(0.26);
});
