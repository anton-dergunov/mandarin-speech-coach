import { EndOfSpeech } from "./silence";

/** The library takes 30. */
const LONGEST_SECONDS = 29;
const STEP_MILLISECONDS = 50;

export class MicrophoneError extends Error {}

export interface Take {
  /** Ends the recording by hand. */
  stop(): void;
  /** The recording, however it ended. Fails if something else took the microphone away. */
  finished: Promise<Blob>;
}

/** Resolves when the recorder really runs, so that nobody speaks too early. */
export type Record = (onLevel: (level: number) => void) => Promise<Take>;

export const record: Record = async (onLevel) => {
  const stream = await open();
  const context = new AudioContext();
  context.resume().catch(() => {}); // Safari starts it asleep; it may be closed before it wakes
  const recorder = new MediaRecorder(stream, { audioBitsPerSecond: 128_000 });
  const track = stream.getAudioTracks()[0]!;
  const pieces: Blob[] = [];
  let interrupted = false;
  let timer: ReturnType<typeof setInterval> | undefined;

  const stop = () => {
    if (recorder.state !== "inactive") recorder.stop();
  };
  const interrupt = () => {
    interrupted = true;
    stop();
  };
  track.addEventListener("ended", interrupt); // unplugged, or permission taken back
  track.addEventListener("mute", interrupt); // a call, on a phone

  const finished = new Promise<Blob>((resolve, reject) => {
    recorder.addEventListener("dataavailable", (event) => pieces.push(event.data));
    recorder.addEventListener("stop", () => {
      clearInterval(timer);
      for (const one of stream.getTracks()) one.stop();
      void context.close();
      if (interrupted) reject(new MicrophoneError("The recording was interrupted. Try again."));
      else resolve(new Blob(pieces, { type: recorder.mimeType }));
    });
  });
  finished.catch(() => {}); // the caller handles it; this only keeps it from counting as lost

  const analyser = context.createAnalyser();
  analyser.fftSize = 2048;
  context.createMediaStreamSource(stream).connect(analyser);
  const samples = new Float32Array(analyser.fftSize);

  await new Promise<void>((resolve) => {
    recorder.addEventListener("start", () => resolve(), { once: true });
    recorder.start();
  });
  const end = new EndOfSpeech();
  const began = performance.now();
  timer = setInterval(() => {
    analyser.getFloatTimeDomainData(samples);
    const level = Math.sqrt(samples.reduce((sum, one) => sum + one * one, 0) / samples.length);
    const seconds = (performance.now() - began) / 1000;
    onLevel(level);
    if (end.hear(level, seconds) || seconds >= LONGEST_SECONDS) stop();
  }, STEP_MILLISECONDS);
  return { stop, finished };
};

async function open(): Promise<MediaStream> {
  if (!navigator.mediaDevices) {
    throw new MicrophoneError("The browser allows the microphone only on localhost or over HTTPS.");
  }
  try {
    return await navigator.mediaDevices.getUserMedia({
      // All three are made for calls. They can bend the pitch and cut off quiet beginnings.
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
    });
  } catch (error) {
    throw new MicrophoneError(explain(error instanceof Error ? error.name : ""));
  }
}

export function explain(name: string): string {
  switch (name) {
    case "NotAllowedError":
      return "The microphone is not allowed. Allow it for this page in the browser's settings.";
    case "NotFoundError":
      return "No microphone was found.";
    case "NotReadableError":
      return "Another app is using the microphone.";
    default:
      return "The microphone could not be started.";
  }
}
