import { Fragment, type ReactNode, useEffect, useRef, useState } from "react";
import type { Analysis, ExpectedSyllable, Tone } from "../analysis";
import { Contour } from "../Contour";
import { Curve } from "../Curve";
import { withToneMark } from "../pinyin";
import {
  comparisons, GUIDE, hasPage, type Page, type Pair, recordingOf, syllablesOf,
} from "./content";
import { Mouth } from "./Mouth";

interface Props {
  page: Page;
  /** Somebody speaks, so nothing can be played or chosen. */
  busy: boolean;
  onGo(page: Page): void;
  onBack(): void;
  onClose(): void;
  /** Puts a word on the practice page. */
  onTry(word: string): void;
  /** Plays one after another as one sound. Fails with a message for the learner. */
  hear(sounds: Promise<Blob>[]): Promise<void>;
  /** Makes a sound ready, so that it starts at once. */
  prepare(sound: Blob): Promise<void>;
  /** The reference voice. */
  say(word: string): Promise<Blob>;
  /** What the reference voice has said of it. */
  known(word: string): Analysis | undefined;
  describe(word: string): Promise<ExpectedSyllable[]>;
}

/** A sound that starts sooner needs no notice. One that flashes up only disturbs. */
const PATIENCE_MILLISECONDS = 400;

/** How to make every sound and every tone, and what changes when they meet. */
export function Guide(props: Props) {
  const { page, busy, onGo, onBack, onClose } = props;
  const [problem, setProblem] = useState<string>();
  const [waiting, setWaiting] = useState(false);
  const top = useRef<HTMLElement>(null);
  const turn = useRef(0);
  useEffect(() => {
    turn.current += 1;
    setProblem(undefined);
    setWaiting(false);
    top.current?.focus({ preventScroll: true });
    top.current?.scrollIntoView?.({ block: "start" });
  }, [page]);

  const play = async (...sounds: Promise<Blob>[]) => {
    const mine = ++turn.current;
    setProblem(undefined);
    setWaiting(false);
    const late = setTimeout(() => mine === turn.current && setWaiting(true), PATIENCE_MILLISECONDS);
    try {
      await props.hear(sounds);
    } catch (error) {
      if (mine === turn.current) setProblem(error instanceof Error ? error.message : "This cannot be played.");
    }
    clearTimeout(late);
    if (mine === turn.current) setWaiting(false);
  };
  const tools: Tools = {
    ...props,
    playWords: (...words) => void play(...words.map(props.say)),
    playRecording: (key) => void play(recordingOf(key)),
  };

  return (
    <section className="guide" aria-label="Guide" ref={top} tabIndex={-1}>
      <nav>
        <button className="button round" aria-label="Back" onClick={onBack}>‹</button>
        {page.at !== "start" && (
          <button className="button plain" onClick={() => onGo({ at: "start" })}>All sounds and tones</button>
        )}
        <button className="button round push" aria-label="Close the guide" onClick={onClose}>✕</button>
      </nav>
      <p className={problem ? "status" : "status waiting"} role="status">
        {problem ?? (waiting && !busy ? "Fetching the voice…" : "")}
      </p>
      {page.at === "start" ? <Start {...tools} />
        : page.at === "credits" ? <Credits />
        : page.at === "rule" ? <RulePage id={page.id} {...tools} />
        : page.at === "tone" ? <TonePage id={page.id} beside={page.beside} {...tools} />
        : <SoundPage part={page.at} id={page.id} beside={page.beside} {...tools} />}
    </section>
  );
}

interface Tools extends Props {
  playWords(...words: string[]): void;
  playRecording(key: string): void;
}

function Start({ onGo }: Tools) {
  return (
    <>
      <h2>Sounds and tones</h2>
      <h3>Tones</h3>
      <div className="tiles">
        {Object.entries(GUIDE.tones).map(([id, one]) => (
          <button key={id} onClick={() => onGo({ at: "tone", id })}>
            <Contour tone={Number(id) as Tone} /><small>{one.name}</small>
          </button>
        ))}
      </div>
      <h3>When tones change</h3>
      <div className="tiles">
        {Object.entries(GUIDE.rules).map(([id, one]) => (
          <button key={id} onClick={() => onGo({ at: "rule", id })}>{one.title}</button>
        ))}
      </div>
      <h3>First sounds of a syllable</h3>
      <div className="tiles">
        {Object.keys(GUIDE.initials).map((id) => (
          <button key={id} className="letters" onClick={() => onGo({ at: "initial", id })}>{id}</button>
        ))}
      </div>
      <button className="link credits" onClick={() => onGo({ at: "credits" })}>Who made the recordings and drawings</button>
    </>
  );
}

function SoundPage({ part, id, beside, ...tools }: Tools & { part: "initial" | "final"; id: string; beside?: string }) {
  const sound = (part === "initial" ? GUIDE.initials : GUIDE.finals)[id]!;
  return (
    <>
      <h2><span className="letters">{id}</span> <Person of={sound.recording} {...tools} /></h2>
      <Confused part={part} id={id} beside={beside} {...tools} />
      <h3>Do this</h3>
      <ol>{sound.do.map((one) => <li key={one}>{one}</li>)}</ol>
      <h3>Check yourself</h3>
      <p>{sound.check}</p>
      {sound.mouth && <Mouth tongue={sound.mouth} closes={sound.closes} />}
      <Confused part={part} id={id} beside={beside} others {...tools} />
      {sound.spelling && <><h3>Spelling</h3><p>{sound.spelling}</p></>}
      <Words words={sound.words} {...tools} />
      <More sources={sound.sources}>
        <p>In phonetic letters: <span className="ipa">[{sound.ipa}]</span>, {sound.name}.</p>
        {sound.more.map((one) => <p key={one}>{one}</p>)}
      </More>
    </>
  );
}

function TonePage({ id, beside, ...tools }: Tools & { id: string; beside?: string }) {
  const tone = GUIDE.tones[id]!;
  return (
    <>
      <h2><Contour tone={Number(id) as Tone} /> {tone.name} <Person of={tone.recording} {...tools} /></h2>
      <Confused part="tone" id={id} beside={beside} {...tools} />
      <h3>Do this</h3>
      <p>{tone.do}</p>
      <h3>Mind</h3>
      <p>{tone.trap}</p>
      <Examples words={tone.words} {...tools} />
      <Confused part="tone" id={id} beside={beside} others {...tools} />
      {tone.leads && (
        <p><button className="link" onClick={() => tools.onGo({ at: "rule", id: tone.leads! })}>{GUIDE.rules[tone.leads]!.title}</button></p>
      )}
      <More sources={tone.sources}>{tone.more.map((one) => <p key={one}>{one}</p>)}</More>
    </>
  );
}

function RulePage({ id, ...tools }: Tools & { id: string }) {
  const rule = GUIDE.rules[id]!;
  return (
    <>
      <h2>{rule.title}</h2>
      {rule.text.map((one) => <p key={one}>{one}</p>)}
      {rule.words.length > 0 && <Examples words={rule.words} {...tools} />}
      <More sources={rule.sources} />
    </>
  );
}

/** A syllable said by a person, not by a synthetic voice. */
function Person({ of, busy, playRecording, prepare }: Tools & { of: string }) {
  useEffect(() => {
    recordingOf(of).then(prepare).catch(() => {}); // who wants to hear it is told
  }, [of, prepare]);
  return (
    <button className="button person" disabled={busy} onClick={() => playRecording(of)}>
      ▶ {withToneMark(of)}<small>a person</small>
    </button>
  );
}

/** With `beside` only the comparison with what was heard, for the top of the page. Else all others. */
function Confused({ part, id, beside, others, ...tools }: Tools & {
  part: Pair["part"]; id: string; beside?: string; others?: boolean;
}) {
  const all = comparisons(part, id).filter(({ other }) => (other === beside) !== Boolean(others));
  if (!all.length) return null;
  const name = (one: string) => part === "tone" ? <Contour tone={Number(one) as Tone} /> : one;
  return (
    <>
      {others && <h3>Easily confused</h3>}
      {all.map(({ other, words, tell }) => (
        <div key={other} className={others ? "pair" : "pair heard-instead"}>
          <h4>
            {name(id)} or{" "}
            {hasPage(part, other)
              ? <button className="link" onClick={() => tools.onGo({ at: part, id: other, beside: others ? undefined : id })}>{name(other)}</button>
              : name(other)}
            {!others && <small>mixed up here</small>}
          </h4>
          <p>{tell}</p>
          <div className="actions">
            {words.map((word) => (
              <button key={word} className="button" disabled={tools.busy} onClick={() => tools.playWords(word)}>
                ▶ <Said word={word} />
              </button>
            ))}
            <button className="button" disabled={tools.busy} onClick={() => tools.playWords(...words)}>▶ Both</button>
          </div>
        </div>
      ))}
    </>
  );
}

function Words({ words, busy, playWords, onTry }: Tools & { words: string[] }) {
  return (
    <>
      <h3>Try it</h3>
      <ul className="words">
        {words.map((word) => (
          <li key={word}>
            <button className="button round" disabled={busy} aria-label={`Hear ${word}`} onClick={() => playWords(word)}>▶</button>
            <span><Said word={word} /> <small>{GUIDE.words[word]!.meaning}</small></span>
            <button className="button" disabled={busy} aria-label={`Say ${word}`} onClick={() => onTry(word)}>Say it</button>
          </li>
        ))}
      </ul>
    </>
  );
}

/** Semitones, wide enough for every example, so that all can be compared by eye. */
const SCALE: [number, number] = [-9, 8];

/** Words with their curves: the usual shape, and over it the reference voice once it was heard. */
function Examples({ words, busy, playWords, onTry, describe, known }: Tools & { words: string[] }) {
  const [shapes, setShapes] = useState<Record<string, ExpectedSyllable[]>>({});
  useEffect(() => {
    let gone = false;
    for (const word of words) {
      // Without the curves the page still explains.
      describe(word).then((all) => gone || setShapes((before) => ({ ...before, [word]: all })), () => {});
    }
    return () => {
      gone = true;
    };
  }, [words, describe]);
  return (
    <>
      <h3>Hear and see</h3>
      <div className="examples">
        {words.map((word) => (
          <div key={word} className="example">
            <div className="syllables">
              {syllablesOf(word).map(({ character, pinyin, tone }, at) => {
                const expected = shapes[word]?.[at]?.expected;
                return (
                  <span key={at} className={`syllable tone-${tone}`}>
                    <Contour tone={tone} />
                    <span className="pinyin">{withToneMark(pinyin)}</span>
                    <span className="character" lang="zh-Hans">{character}</span>
                    {expected && (
                      <Curve tone={tone} expected={expected} scale={SCALE}
                        reference={known(word)?.target[at]?.melody.said.points} />
                    )}
                  </span>
                );
              })}
            </div>
            <small>{GUIDE.words[word]!.meaning}</small>
            <div className="actions">
              <button className="button round" disabled={busy} aria-label={`Hear ${word}`} onClick={() => playWords(word)}>▶</button>
              <button className="button" disabled={busy} aria-label={`Say ${word}`} onClick={() => onTry(word)}>Say it</button>
            </div>
          </div>
        ))}
      </div>
      <p className="caption">The band is usual for native speakers. The thin line is the reference voice, once you have heard it.</p>
    </>
  );
}

const Said = ({ word }: { word: string }) => (
  <>
    <span lang="zh-Hans">{word}</span>{" "}
    {syllablesOf(word).map(({ pinyin, tone }, at) => (
      <span key={at} className={`said-as tone-${tone}`}>{withToneMark(pinyin)}</span>
    ))}
  </>
);

function More({ sources, children }: { sources: string[]; children?: ReactNode }) {
  return (
    <details className="more">
      <summary>More</summary>
      {children}
      <p>Sources: {sources.map((one, at) => (
        <Fragment key={one}>{at > 0 && "; "}<Outside to={GUIDE.sources[one]!.url}>{GUIDE.sources[one]!.title}</Outside></Fragment>
      ))}.</p>
    </details>
  );
}

function Credits() {
  return (
    <>
      <h2>Recordings and drawings</h2>
      <p>The syllables marked “a person” come from Wikimedia Commons. They were trimmed, cleaned of noise and made equally loud.</p>
      <ul className="credit-list">
        {Object.entries(GUIDE.recordings).map(([key, one]) => (
          <li key={key}>
            <Outside to={one.page}>{withToneMark(key)}</Outside> {one.author}, <Outside to={one.licenceUrl}>{one.licence}</Outside>
          </li>
        ))}
      </ul>
      <p>
        The mouth is drawn after <Outside to="https://commons.wikimedia.org/wiki/File:Voiceless_alveolo-palatal_fricative_articulation.svg">a drawing by Tavin and Nardog</Outside>,{" "}
        <Outside to="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</Outside>. We cut it, added labels, and drew the tongue for zh, ch and sh anew. Ours has the same licence.
      </p>
    </>
  );
}

const Outside = ({ to, children }: { to: string; children: ReactNode }) =>
  <a href={to} target="_blank" rel="noreferrer">{children}</a>;
