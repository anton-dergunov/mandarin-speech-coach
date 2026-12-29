import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { ExpectedSyllable } from "./analysis";
import { Attempts } from "./Attempts";
import { type Coach, CoachError, type Status } from "./coach";
import { Columns } from "./Columns";
import { type Attempt, columnsOf, firstToLookAt, nothingHeard, onScaleOf, scaleOf } from "./comparison";
import { Detail } from "./Detail";
import type { Player } from "./player";
import type { Record as StartRecording, Take } from "./recorder";
import { useWidth } from "./useWidth";

const EXAMPLES = [
  "今天天气很好", "谢谢", "你好，我很好", "他不是老师", "我喜欢机器学习", "明天我想跟老师一起去北京看电影",
];
const WIDE = 980;
const TYPING_MILLISECONDS = 350;

type Phase = "idle" | "starting" | "recording" | "waiting";
interface Problem {
  message: string;
  again?: () => void;
  label?: string;
}

interface Props {
  coach: Coach;
  record: StartRecording;
  player: Player;
}

export function App({ coach, record, player }: Props) {
  const [text, setText] = useState(EXAMPLES[0]!);
  const [outline, setOutline] = useState<{ phrase: string; syllables: ExpectedSyllable[] }>();
  const [unusable, setUnusable] = useState<Problem>();
  const [attempts, setAttempts] = useState<Record<string, Attempt[]>>({});
  const [current, setCurrent] = useState(0);
  const [selected, setSelected] = useState(0);
  const [sheet, setSheet] = useState(false);
  const [phase, setPhase] = useState<Phase>("idle");
  const [problem, setProblem] = useState<Problem>();
  const status = useStatus(coach);
  const take = useRef<Take | null>(null);
  const button = useRef<HTMLButtonElement>(null);
  const field = useRef<HTMLTextAreaElement>(null);
  const [app, appWidth] = useWidth<HTMLDivElement>();
  const [rows, rowsWidth] = useWidth<HTMLDivElement>();
  const wide = appWidth >= WIDE;

  const phrase = outline?.phrase ?? "";
  const tries = useMemo(() => attempts[phrase] ?? [], [attempts, phrase]);
  const attempt = tries[current];
  const columns = useMemo(
    () => columnsOf(outline?.syllables ?? [], attempt?.analysis ?? null), [outline, attempt]);
  const scale = useMemo(() => scaleOf(outline?.syllables ?? [], tries), [outline, tries]);
  const heardSomething = attempt !== undefined && !nothingHeard(attempt.analysis);
  const column = heardSomething ? columns[selected] : undefined;
  const ready = outline !== undefined && phrase === text.trim() && !unusable;

  // Look at the phrase as soon as the typing pauses.
  const describe = useCallback(async (wanted: string, isWanted: () => boolean) => {
    try {
      const syllables = await coach.describe(wanted);
      if (!isWanted()) return;
      setOutline({ phrase: wanted, syllables });
      setUnusable(undefined);
    } catch (error) {
      if (!isWanted()) return;
      const again = error instanceof CoachError && error.retry
        ? () => void describe(wanted, () => true) : undefined;
      setUnusable({ message: messageOf(error), again });
    }
  }, [coach]);
  useEffect(() => {
    const wanted = text.trim();
    if (!wanted) return;
    let latest = true;
    const timer = setTimeout(() => void describe(wanted, () => latest), TYPING_MILLISECONDS);
    return () => {
      latest = false;
      clearTimeout(timer);
    };
  }, [text, describe]);

  // A new attempt, or another phrase: show the latest one, before anything old is painted.
  useLayoutEffect(() => {
    const latest = attempts[phrase]?.at(-1);
    setCurrent(Math.max(0, (attempts[phrase]?.length ?? 0) - 1));
    setSelected(latest ? firstToLookAt(columnsOf([], latest.analysis)) : 0);
    setSheet(false);
  }, [attempts, phrase]);

  const send = async (recording: Blob, said: string) => {
    setPhase("waiting");
    setProblem(undefined);
    try {
      const analysis = await coach.analyze(recording, said);
      setAttempts((all) => ({ ...all, [said]: [...(all[said] ?? []), { recording, analysis }] }));
    } catch (error) {
      const again = error instanceof CoachError && error.retry;
      setProblem({
        message: messageOf(error),
        again: again ? () => void send(recording, said) : undefined,
        label: "Send again",
      });
    }
    setPhase("idle");
  };

  const recordOrStop = async () => {
    if (take.current) return take.current.stop();
    if (phase !== "idle" || !ready) return;
    coach.wake();
    player.stop();
    setSheet(false);
    setProblem(undefined);
    setPhase("starting");
    let recording: Blob;
    try {
      take.current = await record((level) =>
        button.current?.style.setProperty("--level", loudness(level).toFixed(2)));
      setPhase("recording");
      recording = await take.current.finished;
    } catch (error) {
      setProblem({ message: messageOf(error) });
      setPhase("idle");
      return;
    } finally {
      take.current = null;
    }
    await send(recording, phrase);
  };

  const play = (start?: number, end?: number) => {
    if (!attempt || phase !== "idle") return;
    player.play(attempt.recording, start, end).catch(() =>
      setProblem({ message: "The browser cannot play this recording." }));
  };
  const select = (index: number) => {
    setSelected(index);
    const said = columns[index]?.said;
    if (said) play(said.start, said.end);
  };
  const step = (by: 1 | -1) => select((selected + by + columns.length) % columns.length);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.target === field.current || event.metaKey || event.ctrlKey || event.altKey) return;
      if (event.key === " ") {
        // Also when a button has the focus: after a tap on a syllable, space means "again".
        event.preventDefault();
        if (!event.repeat) void recordOrStop();
      } else if (phase !== "idle") return;
      else if (event.key === "p") play();
      else if (event.key === "ArrowRight" && column) step(1);
      else if (event.key === "ArrowLeft" && column) step(-1);
      else if (event.key === "Escape") setSheet(false);
    };
    const onKeyUp = (event: KeyboardEvent) => {
      if (event.key === " " && event.target !== field.current) event.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("keyup", onKeyUp);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("keyup", onKeyUp);
    };
  });

  const earlier = tries[current - 1];
  const position = attempt && attempt.analysis.pairs[selected]?.target;
  const detail = column && attempt && (
    <Detail column={column} scale={scale} onStep={step}
      before={earlier && typeof position === "number"
        ? onScaleOf(attempt.analysis, earlier.analysis, position) : null}
      onPlay={() => column.said && play(column.said.start, column.said.end)}
      onClose={wide ? undefined : () => setSheet(false)} />
  );
  const list = <Attempts attempts={tries} current={current} onChoose={(index) => {
    setCurrent(index);
    setSelected((at) => Math.min(at, tries[index]!.analysis.pairs.length - 1));
  }} />;

  return (
    <div className={`app ${phase}`} ref={app}>
      <header>
        <textarea ref={field} lang="zh-Hans" rows={1} value={text} aria-label="Phrase"
          placeholder="A phrase in Chinese characters" disabled={phase !== "idle"}
          onChange={(event) => setText(event.target.value.replaceAll("\n", ""))}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.nativeEvent.isComposing) {
              event.preventDefault();
              event.currentTarget.blur();
            }
          }} />
        <Examples disabled={phase !== "idle"} onChoose={setText} />
      </header>
      <main>
        <div className="content" ref={rows}>
          {status === "failed" && <Notice message="The speech model could not be loaded. The server's window says why." />}
          {text.trim() && unusable && <Notice {...unusable} />}
          {problem && <Notice {...problem} />}
          {attempt && !heardSomething && phase === "idle" && (
            <Notice message="Nothing was heard. Play the recording: is your voice in it?" />
          )}
          {outline && !(unusable && phrase !== text.trim()) && (
            <Columns columns={columns} scale={scale} width={rowsWidth}
              selected={column ? selected : null}
              onSelect={(index) => {
                select(index);
                setSheet(true);
              }} />
          )}
          {!wide && tries.length > 0 && <div className="below">{list}</div>}
        </div>
      </main>
      <footer>
        {attempt ? <button className="button" disabled={phase !== "idle"} onClick={() => play()}>▶ Play</button> : <span />}
        <button ref={button} className="record" disabled={!ready || phase === "waiting" || phase === "starting"}
          aria-label={phase === "recording" ? "Stop" : "Record"} onClick={() => void recordOrStop()}>
          {phase === "recording" ? <StopSign /> : <Microphone />}
        </button>
        <p className="hint" role="status">{hint(phase, status, attempt !== undefined)}</p>
      </footer>
      {wide && <aside>{detail}{list}</aside>}
      {!wide && sheet && detail && (
        <>
          <button className="shade" aria-label="Close" tabIndex={-1} onClick={() => setSheet(false)} />
          <div className="sheet" role="dialog" aria-label="One syllable">{detail}</div>
        </>
      )}
    </div>
  );
}

function hint(phase: Phase, status: Status | "unreachable", again: boolean) {
  if (phase === "starting") return "One moment…";
  if (phase === "recording") return <><b>Speak now</b><br />stops when you do</>;
  if (status === "loading") return <><b>Getting ready…</b><br />{phase === "waiting" ? "your recording waits" : "you can already speak"}</>;
  if (phase === "waiting") return <b>Listening…</b>;
  return (
    <>{again ? "Try again" : "Press and say it"}<br />
      <span className="keys"><kbd>Space</kbd>{again && <> <kbd>P</kbd> <kbd>←</kbd> <kbd>→</kbd></>}</span></>
  );
}

function Notice({ message, again, label = "Try again" }: Problem) {
  return (
    <div className="notice" role="alert">
      <p>{message}</p>
      {again && <button className="button" onClick={again}>{label}</button>}
    </div>
  );
}

function Examples({ disabled, onChoose }: { disabled: boolean; onChoose(phrase: string): void }) {
  const box = useRef<HTMLDetailsElement>(null);
  return (
    <details className="examples" ref={box} inert={disabled}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
      }}>
      <summary className="button">Examples</summary>
      <div className="menu">
        {EXAMPLES.map((one) => (
          <button key={one} lang="zh-Hans" onClick={() => {
            onChoose(one);
            box.current!.open = false;
          }}>{one}</button>
        ))}
      </div>
    </details>
  );
}

/** Asks until the model is there. */
function useStatus(coach: Coach): Status | "unreachable" {
  const [status, setStatus] = useState<Status | "unreachable">("ready");
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let gone = false;
    const look = async () => {
      const found = await coach.status().catch(() => "unreachable" as const);
      if (gone) return;
      setStatus(found);
      if (found === "loading" || found === "unreachable") timer = setTimeout(look, 1000);
    };
    void look();
    return () => {
      gone = true;
      clearTimeout(timer);
    };
  }, [coach]);
  return status;
}

const messageOf = (error: unknown): string =>
  error instanceof Error ? error.message : "Something went wrong.";

/** From a root mean square to 0…1 as the ear judges it. */
const loudness = (level: number): number =>
  Math.min(1, Math.max(0, (20 * Math.log10(level || 1e-9) + 60) / 50));

const Microphone = () => (
  <svg viewBox="0 0 24 24" aria-hidden><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></svg>
);
const StopSign = () => (
  <svg viewBox="0 0 24 24" aria-hidden><rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" /></svg>
);
