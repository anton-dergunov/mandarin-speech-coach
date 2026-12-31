import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { ExpectedSyllable } from "./analysis";
import { Attempts } from "./Attempts";
import { By } from "./By";
import { type Coach, CoachError, type Spoken, type Status, type Voice } from "./coach";
import { Columns } from "./Columns";
import {
  type Attempt, columnsOf, firstToLookAt, nothingHeard, onScaleOf, referenceAt, saidAt, scaleOf,
  type Unit, wordAround,
} from "./comparison";
import { Detail } from "./Detail";
import { Guide } from "./guide/Guide";
import { type Page, SECOND_VOICE, voiceOf } from "./guide/content";
import { remember, remembered } from "./memory";
import { Menu } from "./Menu";
import type { Part, Player } from "./player";
import type { Record as StartRecording, Take } from "./recorder";
import { Settings } from "./Settings";
import { Splitter, useSide } from "./Splitter";
import { useReference } from "./useReference";
import { useWidth } from "./useWidth";

const EXAMPLES = [
  "今天天气很好", "谢谢", "你好，我很好", "他不是老师", "我喜欢机器学习", "明天我想跟老师一起去北京看电影",
];
const WIDE = 980;
/** All the buttons beside each other. */
const ROOM_FOR_BUTTONS = 700;
const TYPING_MILLISECONDS = 350;
const SPEEDS = [1, 0.75, 0.5];
/** At this speed a slow recording plays instead of a stretched one, where there is one. */
const SLOW_SPEED = 0.75;
/** Four decibels below the reference. Chosen by ear: at the same level one's own voice seemed louder. */
export const OWN_VOLUME = 0.6;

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
  const [selected, setSelected] = useState<number | null>(null);
  const [sheet, setSheet] = useState(false);
  /** The pages of the guide, the open one last. They stay when it is closed. */
  const [pages, setPages] = useState<Page[]>([{ at: "start" }]);
  const [guide, setGuide] = useState(false);
  /** The guide takes the whole page. Stays so until it is made small again, or a word is tried. */
  const [large, setLarge] = useState(false);
  /** The phrase that was left to try a word of the guide. */
  const [left, setLeft] = useState<string>();
  const [phase, setPhase] = useState<Phase>("idle");
  const [problem, setProblem] = useState<Problem>();
  const [speed, setSpeed] = useState(1);
  const [unit, setUnit] = useState<Unit>("syllable");
  const voices = useVoices(coach);
  const [chosen, setChosen] = useState(() => remembered("voice"));
  // One that is gone since then counts as none.
  const voice = voices.length && !voices.some((one) => one.id === chosen) ? null : chosen;
  const reference = useReference(coach);
  /** Somebody waits to hear the reference voice. */
  const [fetching, setFetching] = useState(false);
  const [silent, setSilent] = useState<Problem>();
  const [substitute, setSubstitute] = useState<string>();
  const substituteNamed = useRef(false);
  /** Goes up with everything that is played or recorded, so that a late sound does not disturb. */
  const turn = useRef(0);
  const status = useStatus(coach);
  const take = useRef<Take | null>(null);
  const button = useRef<HTMLButtonElement>(null);
  const field = useRef<HTMLTextAreaElement>(null);
  const [app, appWidth] = useWidth<HTMLDivElement>();
  const [rows, rowsWidth] = useWidth<HTMLDivElement>();
  const wide = appWidth >= WIDE;
  const side = useSide(appWidth);
  const covered = guide && large;

  const phrase = outline?.phrase ?? "";
  /** Some words another voice says better than the best one. Whoever has chosen a voice hears that one. */
  const speakerOf = (wanted: string) => voice ?? voiceOf(wanted);
  const first = voices[0]?.id ?? null;
  /** The better of the two Gemini voices that is not speaking anyway. */
  const otherThan = (speaker: string | null) => (speaker ?? first) === first ? SECOND_VOICE : first;
  /** Google's second voice. Whoever has chosen a voice on this computer sends nothing, so there is none. */
  const comparable = voices.some((one) => one.id === SECOND_VOICE && one.speaks_new_phrases)
    && voices.find((one) => one.id === voice)?.runs !== "local";
  const tries = useMemo(() => attempts[phrase] ?? [], [attempts, phrase]);
  const attempt = tries[current];
  const theirs = reference.known(phrase, speakerOf(phrase));
  const model = theirs?.analysis ?? null;
  const spoken = theirs?.spoken;
  /** The chosen voice says this phrase badly, so another one does it. */
  const replaced = voice && spoken && spoken.voice !== voice && !spoken.fallback;
  const columns = useMemo(
    () => columnsOf(outline?.syllables ?? [], attempt?.analysis ?? null, model),
    [outline, attempt, model]);
  const scale = useMemo(
    () => scaleOf(outline?.syllables ?? [], tries, model), [outline, tries, model]);
  const heardSomething = attempt !== undefined && !nothingHeard(attempt.analysis);
  const column = selected === null ? undefined : columns[selected];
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
    setSelected(latest && !nothingHeard(latest.analysis)
      ? firstToLookAt(columnsOf([], latest.analysis)) : null);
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

  /** Every request goes through here. Only for a phrase that is complete: Google may get it. */
  const ask = (wanted: string, by: string | null, exact = false, slow = false) => {
    const asked = reference.ask(wanted, by, exact, slow);
    asked.spoken.then((one) => {
      if (!one.fallback || substituteNamed.current) return;
      substituteNamed.current = true;
      setSubstitute(one.voice);
    }, () => {}); // who wants to hear it is told
    return asked;
  };
  /** Stops what is playing or awaited. The answer says later whether this is still wanted. */
  const begin = () => {
    const mine = ++turn.current;
    player.stop();
    setFetching(false);
    setSilent(undefined);
    return () => mine === turn.current;
  };
  useEffect(() => {
    turn.current += 1;
    setFetching(false);
    setSilent(undefined);
  }, [text]);

  const recordOrStop = async () => {
    if (take.current) return take.current.stop();
    if (phase !== "idle" || !ready) return;
    coach.wake();
    begin();
    ask(phrase, speakerOf(phrase));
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

  const play = (parts: Part[], at = speed) =>
    player.play(parts, at).catch(() =>
      setSilent({ message: "The browser cannot play this recording." }));
  const playYours = () => {
    if (!attempt || phase !== "idle") return;
    begin();
    void play([{ recording: attempt.recording, volume: OWN_VOLUME }]);
  };
  /** Waits for the reference voice if need be, and says why if it stays silent. */
  const playReference = async (index?: number, by: Unit = unit) => {
    if (!ready || phase !== "idle") return;
    const wanted = begin();
    const slowly = speed === SLOW_SPEED;
    const there = reference.known(phrase, speakerOf(phrase), false, slowly);
    const enough = index === undefined ? there : there?.analysis;
    if (!enough || !reference.wanted(phrase, speakerOf(phrase), slowly)) setFetching(true);
    try {
      const asked = ask(phrase, speakerOf(phrase), false, slowly);
      const spoken: Spoken = await asked.spoken;
      let at: { start: number; end: number } | null = null;
      if (index !== undefined) {
        const analysis = await asked.analysis;
        at = referenceAt(columnsOf(outline.syllables, attempt?.analysis ?? null, analysis), index, by);
      }
      // If nothing was heard in it, there are no times, and the whole phrase plays.
      // A slow recording is slow already. Stretched, it would be slower than asked for.
      const rate = spoken.voice.endsWith("-slow") ? 1 : speed;
      if (wanted()) await play([{ recording: spoken.sound, ...at }], rate);
    } catch (error) {
      if (wanted()) setSilent({ message: messageOf(error) });
    }
    if (wanted()) setFetching(false);
  };
  const playYourPart = (index: number, by: Unit = unit) => {
    const at = attempt && phase === "idle" && saidAt(columns, index, by);
    if (!at) return;
    begin();
    void play([{ recording: attempt.recording, volume: OWN_VOLUME, ...at }]);
  };
  /** Yours, then theirs. */
  const select = (index: number) => {
    setSelected(index);
    setGuide(false);
    if (phase !== "idle" || !columns[index]?.target) return;
    const yours = attempt && saidAt(columns, index, unit);
    if (!yours) return void playReference(index);
    const at = referenceAt(columns, index, unit);
    begin();
    const parts: Part[] = [{ recording: attempt.recording, volume: OWN_VOLUME, ...yours }];
    if (spoken && at) parts.push({ recording: spoken.sound, ...at });
    else if (ready) ask(phrase, speakerOf(phrase)); // for the next tap
    void play(parts);
  };
  const step = (by: 1 | -1) =>
    select(selected === null ? (by === 1 ? 0 : columns.length - 1)
      : (selected + by + columns.length) % columns.length);
  const nextSpeed = () => setSpeed(SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length]!);
  const chooseVoice = (id: string | null) => {
    if (reference.wanted(phrase, speakerOf(phrase))) ask(phrase, id ?? voiceOf(phrase));
    setChosen(id);
    remember("voice", id);
  };

  const explain = (page: Page) => {
    setPages([page]);
    setGuide(true);
  };
  const hear = async (sounds: Promise<Blob>[]) => {
    const wanted = begin();
    try {
      const recordings = await Promise.all(sounds);
      if (wanted()) await player.play(recordings.map((recording) => ({ recording })), speed);
    } catch (error) {
      if (wanted()) throw error;
    }
  };
  const tryWord = (word: string) => {
    const phraseLeft = left ?? text.trim();
    setLeft(phraseLeft && phraseLeft !== word ? phraseLeft : undefined);
    setText(word);
    ask(word, speakerOf(word));
    setLarge(false);
    if (!wide) setGuide(false);
  };
  /** Another phrase, by hand or from the examples: there is nothing to go back to. */
  const choose = (wanted: string) => {
    setLeft(undefined);
    setText(wanted);
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.target === field.current || event.metaKey || event.ctrlKey || event.altKey) return;
      const key = event.key.toLowerCase();
      if (event.key === "Escape") {
        if (covered) setLarge(false);
        else if (guide) setGuide(false);
        else setSheet(false);
      } else if (covered) return; // the keys are for what cannot be seen now
      else if (event.key === " ") {
        // Also when a button has the focus: after a tap on a syllable, space means "again".
        event.preventDefault();
        if (!event.repeat) void recordOrStop();
      } else if (phase !== "idle") return;
      else if (key === "p" && !event.shiftKey) playYours();
      else if (key === "r" && !event.shiftKey) void playReference();
      else if (key === "p" && selected !== null) playYourPart(selected);
      else if (key === "r" && selected !== null && column?.target) void playReference(selected);
      else if (key === "s") nextSpeed();
      else if (event.key === "ArrowRight" && columns.length) step(1);
      else if (event.key === "ArrowLeft" && columns.length) step(-1);
    };
    const onKeyUp = (event: KeyboardEvent) => {
      if (event.key === " " && !covered && event.target !== field.current) event.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("keyup", onKeyUp);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("keyup", onKeyUp);
    };
  });

  const earlier = tries[current - 1];
  const position = column?.position ?? null;
  const detail = column && selected !== null && (
    <Detail column={column} scale={scale} onStep={step}
      before={attempt && earlier && heardSomething && position !== null
        ? onScaleOf(attempt.analysis, earlier.analysis, position) : null}
      unit={wordAround(columns, column).length > 1 ? unit : null} onUnit={setUnit}
      onPlay={saidAt(columns, selected, unit) ? () => playYourPart(selected) : undefined}
      onPlayReference={column.target ? () => void playReference(selected) : undefined}
      doubted={spoken?.doubted}
      onExplain={explain} onClose={wide ? undefined : () => setSheet(false)} />
  );
  const explained = guide && (
    <Guide page={pages.at(-1)!} busy={phase !== "idle"} large={large} onLarge={setLarge} describe={coach.describe}
      onGo={(page) => setPages((all) => [...all, page])}
      onBack={() => pages.length > 1 ? setPages(pages.slice(0, -1)) : setGuide(false)}
      onClose={() => setGuide(false)} onTry={tryWord} hear={hear} prepare={player.prepare}
      say={async (word, by, exact) => (await ask(word, voice ?? by, exact).spoken).sound}
      compare={comparable ? async (word, by, exact) =>
        (await ask(word, otherThan(voice ?? by), exact).spoken).sound : undefined}
      doubted={(word, by, exact, second) => reference.known(
        word, second ? otherThan(voice ?? by) : voice ?? by, exact)?.spoken.doubted ?? false}
      known={(word) => reference.known(word, speakerOf(word))?.analysis} />
  );
  const list = <Attempts attempts={tries} current={current} onChoose={(index) => {
    setCurrent(index);
    setSelected((at) => at === null ? null : Math.min(at, tries[index]!.analysis.pairs.length - 1));
  }} />;

  return (
    <div className={`app ${phase}${wide && appWidth - side.width < ROOM_FOR_BUTTONS ? " narrow" : ""}`} ref={app} style={{ "--side": `${side.width}px` }}>
      <header>
        <textarea ref={field} lang="zh-Hans" rows={1} value={text} aria-label="Phrase"
          placeholder="A phrase in Chinese characters" disabled={phase !== "idle"}
          onChange={(event) => choose(event.target.value.replaceAll("\n", ""))}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.nativeEvent.isComposing) {
              event.preventDefault();
              event.currentTarget.blur();
            }
          }} />
        <Menu sign="Examples" disabled={phase !== "idle"}>
          {(close) => EXAMPLES.map((one) => (
            <button key={one} lang="zh-Hans" onClick={() => {
              choose(one);
              ask(one, speakerOf(one));
              close();
            }}>{one}</button>
          ))}
        </Menu>
        <button className="button round book" aria-label="Sounds and tones" aria-pressed={guide}
          disabled={phase !== "idle"} onClick={() => setGuide(!guide)}><Book /></button>
        <Settings voices={voices} chosen={voice} disabled={phase !== "idle"} onChoose={chooseVoice} />
      </header>
      <main inert={covered}>
        <div className="content" ref={rows}>
          {status === "failed" && <Notice message="The speech model could not be loaded. The server's window says why." />}
          {text.trim() && unusable && <Notice {...unusable} />}
          {problem && <Notice {...problem} />}
          {silent && <Notice {...silent} />}
          {substitute && (
            <Notice message={`Google's voice cannot speak now. ${nameOf(voices, substitute)}, on this computer, speaks instead.`}
              again={() => setSubstitute(undefined)} label="OK" />
          )}
          {attempt && !heardSomething && phase === "idle" && (
            <Notice message="Nothing was heard. Play the recording: is your voice in it?" />
          )}
          {left && (
            <button className="link back" disabled={phase !== "idle"} onClick={() => choose(left)}>
              ‹ Back to <span lang="zh-Hans">{left}</span>
            </button>
          )}
          {outline && !(unusable && phrase !== text.trim()) && (
            <Columns columns={columns} scale={scale} width={rowsWidth}
              selected={column ? selected : null}
              onSelect={(index) => {
                select(index);
                setSheet(true);
              }} />
          )}
          {replaced && (
            <p className="caption voice-note">{nameOf(voices, spoken.voice)} speaks here, because {nameOf(voices, voice)} does not say this phrase well.</p>
          )}
          {spoken?.doubted && (
            <p className="caption voice-note"><b>Not sure:</b> a check doubted this recording of the reference voice. It may be wrong.</p>
          )}
          {!wide && tries.length > 0 && <div className="below">{list}</div>}
        </div>
      </main>
      <footer inert={covered}>
        <div className="listen">
          {attempt && <button className="button" disabled={phase !== "idle"} onClick={playYours}>▶ You</button>}
          <button className="button" disabled={!ready || phase !== "idle"} onClick={() => void playReference()}>▶ Reference <By who="AI" doubted={spoken?.doubted} /></button>
          <button className="button speed" aria-label={`Speed: ${speed}×`} disabled={phase !== "idle"} onClick={nextSpeed}>{speed}×</button>
        </div>
        <button ref={button} className="record" disabled={!ready || phase === "waiting" || phase === "starting"}
          aria-label={phase === "recording" ? "Stop" : "Record"} onClick={() => void recordOrStop()}>
          {phase === "recording" ? <StopSign /> : <Microphone />}
        </button>
        <p className="hint" role="status">{hint(phase, status, attempt !== undefined, fetching)}</p>
      </footer>
      {wide && (
        <aside className={covered ? "large" : ""}>{explained || detail}{!covered && list}</aside>
      )}
      {wide && !covered && <Splitter {...side} />}
      {!wide && (explained || (sheet && detail)) && (
        <>
          <button className="shade" aria-label="Close" tabIndex={-1}
            onClick={() => guide ? setGuide(false) : setSheet(false)} />
          <div className={covered ? "sheet large" : "sheet"} role="dialog" aria-label={guide ? "Sounds and tones" : "One syllable"}>
            {explained || detail}
          </div>
        </>
      )}
    </div>
  );
}

function hint(phase: Phase, status: Status | "unreachable", again: boolean, fetching: boolean) {
  if (phase === "starting") return "One moment…";
  if (phase === "recording") return <><b>Speak now</b><br />stops when you do</>;
  if (status === "loading") return <><b>Getting ready…</b><br />{phase === "waiting" ? "your recording waits" : "you can already speak"}</>;
  if (phase === "waiting") return <b>Listening…</b>;
  if (fetching) return <b>Fetching the voice…</b>;
  return (
    <>{again ? "Try again" : "Press and say it"}<br />
      <span className="keys"><kbd>Space</kbd>{again && <> <kbd>P</kbd></>} <kbd>R</kbd> <kbd>S</kbd> <kbd>←</kbd> <kbd>→</kbd></span></>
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

/** Empty until they are known. */
function useVoices(coach: Coach): Voice[] {
  const [voices, setVoices] = useState<Voice[]>([]);
  useEffect(() => {
    let gone = false;
    // Without them the best voice still speaks; there is only nothing to choose.
    coach.voices().then((all) => gone || setVoices(all), () => {});
    return () => {
      gone = true;
    };
  }, [coach]);
  return voices;
}

const nameOf = (voices: Voice[], id: string): string =>
  voices.find((one) => one.id === id)?.name ?? "Another voice";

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
const Book = () => (
  <svg viewBox="0 0 24 24" aria-hidden><path d="M12 6.5C10 5 7.5 4.5 4 4.5v13c3.5 0 6 .5 8 2 2-1.5 4.5-2 8-2v-13c-3.5 0-6 .5-8 2zm0 0v13" /></svg>
);
const StopSign = () => (
  <svg viewBox="0 0 24 24" aria-hidden><rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" /></svg>
);
