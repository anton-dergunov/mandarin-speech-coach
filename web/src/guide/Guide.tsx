import { Fragment, type ReactNode, useEffect, useRef, useState } from "react";
import type { Analysis, ExpectedSyllable, Tone } from "../analysis";
import { By } from "../By";
import { Contour } from "../Contour";
import { Curve } from "../Curve";
import { withToneMark } from "../pinyin";
import {
  comparisons, GUIDE, hasPage, lettersOf, type Page, type Pair, recordingOf, recordingsWith, type Sound,
  SYLLABLES, syllablesOf, voiceOf, wordsWith,
} from "./content";
import { Mouth } from "./Mouth";

interface Props {
  page: Page;
  /** Somebody speaks, so nothing can be played or chosen. */
  busy: boolean;
  /** Takes the whole page. */
  large: boolean;
  onLarge(large: boolean): void;
  onGo(page: Page): void;
  onBack(): void;
  onClose(): void;
  /** Puts a word on the practice page. */
  onTry(word: string): void;
  /** Plays one after another as one sound. Fails with a message for the learner. */
  hear(sounds: Promise<Blob>[]): Promise<void>;
  /** Makes a sound ready, so that it starts at once. */
  prepare(sound: Blob): Promise<void>;
  /** `by` speaks only if the learner has chosen no voice. `exact`: also if it says the word badly. */
  say(word: string, by: string | null, exact: boolean): Promise<Blob>;
  /** By another voice than `say` takes for the same `by`. */
  compare?(word: string, by: string | null, exact: boolean): Promise<Blob>;
  /** Whether a check doubted what `say` has said, or `compare` if it is the `second`. */
  doubted(word: string, by: string | null, exact: boolean, second: boolean): boolean;
  /** What was heard of the word alone. */
  known(word: string): Analysis | undefined;
  describe(word: string): Promise<ExpectedSyllable[]>;
}

/** A sound that starts sooner needs no notice. One that flashes up only disturbs. */
const PATIENCE_MILLISECONDS = 400;

/** How to make every sound and every tone, and what changes when they meet. */
export function Guide(props: Props) {
  const { page, busy, large, onLarge, onGo, onBack, onClose } = props;
  const [problem, setProblem] = useState<string>();
  const [waiting, setWaiting] = useState(false);
  const top = useRef<HTMLElement>(null);
  const turn = useRef(0);
  useEffect(() => {
    turn.current += 1;
    setProblem(undefined);
    setWaiting(false);
    top.current?.focus({ preventScroll: true });
  }, [page]);
  useEffect(() => {
    top.current?.scrollIntoView({ block: "start" });
  }, [page, large]);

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
  const { compare } = props;
  const tools: Tools = {
    ...props,
    playWord: (word) => void play(props.say(word, voiceOf(word), false)),
    playSecond: compare && ((word) => void play(compare(word, voiceOf(word), false))),
    // One voice for both, or they differ in more than the sound.
    playPair: (words, by) => void play(...words.map((word) => props.say(word, by ?? null, true))),
    playPairSecond: compare && ((words, by) =>
      void play(...words.map((word) => compare(word, by ?? null, true)))),
    playRecording: (key) => void play(recordingOf(key)),
  };

  return (
    <section className="guide" aria-label="Guide" ref={top} tabIndex={-1}>
      <nav>
        <button className="button round" aria-label="Back" onClick={onBack}>‹</button>
        {page.at !== "start" && (
          <button className="button plain" onClick={() => onGo({ at: "start" })}>All sounds and tones</button>
        )}
        <button className="button round push resize" aria-label={large ? "Make the guide small" : "Make the guide large"}
          title={large ? "Small" : "Large"} disabled={busy} onClick={() => onLarge(!large)}>
          <svg viewBox="0 0 24 24" aria-hidden>
            <path d={large ? "M10 4v6H4M14 20v-6h6M10 10 4 4M14 14l6 6" : "M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7"} />
          </svg>
        </button>
        <button className="button round" aria-label="Close the guide" onClick={onClose}>✕</button>
      </nav>
      <p className={problem ? "status" : "status waiting"} role="status">
        {problem ?? (waiting && !busy ? "Fetching the voice…" : "")}
      </p>
      {page.at === "start" ? <Start {...tools} />
        : page.at === "credits" ? <Credits />
        : page.at === "table" ? <SyllableTable {...tools} />
        : page.at === "spelling" ? <SpellingPage {...tools} />
        : page.at === "syllable" ? <SyllablePage id={page.id} {...tools} />
        : page.at === "rule" ? <RulePage id={page.id} {...tools} />
        : page.at === "tone" ? <TonePage id={page.id} beside={page.beside} {...tools} />
        : <SoundPage part={page.at} id={page.id} beside={page.beside} {...tools} />}
    </section>
  );
}

interface Tools extends Props {
  playWord(word: string): void;
  playSecond?(word: string): void;
  playPair(words: string[], by?: string): void;
  playPairSecond?(words: string[], by?: string): void;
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
      <h3>Syllables</h3>
      <div className="tiles">
        <button onClick={() => onGo({ at: "table" })}>All {SYLLABLES.size} syllables</button>
        <button onClick={() => onGo({ at: "spelling" })}>Where the letters mislead</button>
      </div>
      <Sounds title="First sounds of a syllable" part="initial" of={GUIDE.initials} onGo={onGo} />
      <Sounds title="The rest of a syllable" part="final" of={GUIDE.finals} onGo={onGo} />
      <button className="link credits" onClick={() => onGo({ at: "credits" })}>Who made the recordings and drawings</button>
    </>
  );
}

/** Those that English lacks come first: they need the guide most. */
function Sounds({ title, part, of, onGo }: {
  title: string; part: "initial" | "final"; of: Record<string, Sound>; onGo: Tools["onGo"];
}) {
  const tiles = (hard: boolean) => (
    <div className="tiles">
      {Object.keys(of).filter((id) => Boolean(of[id]!.hard) === hard).map((id) => (
        <button key={id} className="letters" onClick={() => onGo({ at: part, id })}>{lettersOf(part, id)}</button>
      ))}
    </div>
  );
  return (
    <>
      <h3>{title}</h3>
      <p className="caption">Unlike English</p>
      {tiles(true)}
      <p className="caption">Closer to English</p>
      {tiles(false)}
    </>
  );
}

/** A link to the page of a sound. */
const Letters = ({ part, id, short, onGo }: {
  part: "initial" | "final"; id: string; short?: boolean; onGo: Tools["onGo"];
}) => (
  <button className="link" aria-label={lettersOf(part, id)} onClick={() => onGo({ at: part, id })}>
    {short ? lettersOf(part, id).split(" ")[0] : lettersOf(part, id)}
  </button>
);

function SpellingPage({ onGo }: Tools) {
  return (
    <>
      <h2>Where the letters mislead</h2>
      {GUIDE.spelling.map(({ title, text, about }) => (
        <Fragment key={title}>
          <h3>{title}</h3>
          <p>{text}</p>
          <p className="see">{about.map(([part, id]) => <Letters key={id} part={part} id={id} onGo={onGo} />)}</p>
        </Fragment>
      ))}
      <More sources={["polyu-spelling", "phonology"]} />
    </>
  );
}

/** Initials against finals. */
function SyllableTable({ onGo }: Tools) {
  const initials = ["", ...Object.keys(GUIDE.initials)];
  const at = new Map([...SYLLABLES.values()].map((one) => [`${one.initial} ${one.final}`, one.written]));
  return (
    <>
      <h2>All {SYLLABLES.size} syllables</h2>
      <p>Only a few exclamations are missing. Each has up to four tones.</p>
      <div className="table" tabIndex={0} role="region" aria-label="Table of syllables">
        <table>
          <thead>
            <tr><td />{initials.map((id) => <th key={id} scope="col">{id && <Letters part="initial" id={id} onGo={onGo} />}</th>)}</tr>
          </thead>
          <tbody>
            {Object.keys(GUIDE.finals).map((final) => (
              <tr key={final}>
                <th scope="row"><Letters part="final" id={final} short onGo={onGo} /></th>
                {initials.map((initial) => {
                  const id = at.get(`${initial} ${final}`);
                  return <td key={initial}>{id && <button onClick={() => onGo({ at: "syllable", id })}>{id}</button>}</td>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

/** Put together from the pages of its two sounds. */
function SyllablePage({ id, ...tools }: Tools & { id: string }) {
  const { initial, final } = SYLLABLES.get(id)!;
  const sounds = ([["initial", initial], ["final", final]] as const).filter(([, one]) => one);
  const { spelling } = GUIDE.finals[final]!;
  const words = wordsWith(id);
  return (
    <>
      <h2>
        <span className="letters">{id}</span>
        {recordingsWith(id).map((key) => <Person key={key} of={key} {...tools} />)}
      </h2>
      {sounds.map(([part, one]) => (
        <Fragment key={part}>
          <h3><Letters part={part} id={one} onGo={tools.onGo} /></h3>
          <ol>{(part === "initial" ? GUIDE.initials : GUIDE.finals)[one]!.do.map((step) => <li key={step}>{step}</li>)}</ol>
        </Fragment>
      ))}
      {/* Not where the letters of the two simply stand side by side. */}
      {spelling && (initial + final !== id || final === "i") && <><h3>Spelling</h3><p>{spelling}</p></>}
      <h3>Tones</h3>
      <div className="tiles">
        {([1, 2, 3, 4] as const).map((tone) => (
          <button key={tone} className={`letters tone-${tone}`} onClick={() => tools.onGo({ at: "tone", id: String(tone) })}>
            <span className="said-as">{withToneMark(id + tone)}</span>
          </button>
        ))}
      </div>
      <p className="caption">Not every syllable has words in all four.</p>
      {words.length > 0 && <Words words={words} {...tools} />}
    </>
  );
}

function SoundPage({ part, id, beside, ...tools }: Tools & { part: "initial" | "final"; id: string; beside?: string }) {
  const sound = (part === "initial" ? GUIDE.initials : GUIDE.finals)[id]!;
  return (
    <>
      <h2>
        <span className={sound.letters && sound.letters.length > 3 ? "letters long" : "letters"}>{lettersOf(part, id)}</span>{" "}
        {sound.recording && <Person of={sound.recording} {...tools} />}
      </h2>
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
      <h2>{rule.title}{rule.recording && <Person of={rule.recording} {...tools} />}</h2>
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
      ▶ {withToneMark(of)} <By who="Person" />
    </button>
  );
}

/** With `beside` only the comparison with what was heard, for the top of the page. Else all others. */
function Confused({ part, id, beside, others, ...tools }: Tools & {
  part: Pair["part"]; id: string; beside?: string; others?: boolean;
}) {
  const all = comparisons(part, id).filter(({ other }) => (other === beside) !== Boolean(others));
  if (!all.length) return null;
  const doubted = (words: string[], voice?: string, second = false) =>
    words.some((word) => tools.doubted(word, voice ?? null, true, second));
  const name = (one: string) => part === "tone" ? <Contour tone={Number(one) as Tone} /> : lettersOf(part, one);
  return (
    <>
      {others && <h3>Easily confused</h3>}
      {all.map(({ other, words, voice, second, tell }) => (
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
              <button key={word} className="button" disabled={tools.busy} onClick={() => tools.playPair([word], voice)}>
                ▶ <Said word={word} /> <By who="AI" doubted={doubted([word], voice)} />
              </button>
            ))}
            <button className="button" disabled={tools.busy} onClick={() => tools.playPair(words, voice)}>▶ Both <By who="AI" doubted={doubted(words, voice)} /></button>
            {tools.playPairSecond && second !== false && (
              <button className="button" disabled={tools.busy} aria-label="Both in another voice"
                onClick={() => tools.playPairSecond!(words, voice)}>▶ Both <By who="AI 2" doubted={doubted(words, voice, true)} /></button>
            )}
          </div>
        </div>
      ))}
    </>
  );
}

const First = ({ word, busy, playWord, doubted, beside }: Tools & { word: string; beside?: boolean }) => (
  <button className="button hear" disabled={busy} aria-label={`Hear ${word}${beside ? " in an AI voice" : ""}`}
    onClick={() => playWord(word)}>▶ <By who="AI" doubted={doubted(word, voiceOf(word), false, false)} /></button>
);

/** The same word in another voice. */
const Second = ({ word, busy, playSecond, doubted }: Tools & { word: string }) => playSecond && GUIDE.words[word]!.second !== false && (
  <button className="button hear" disabled={busy} aria-label={`Hear ${word} in another voice`}
    onClick={() => playSecond(word)}>▶ <By who="AI 2" doubted={doubted(word, voiceOf(word), false, true)} /></button>
);

const WhoSpeaks = ({ playSecond }: Tools) => (
  <p className="caption">
    <By who="Person" /> is a recording of a real person. <By who="AI" /> is a synthetic voice
    {playSecond && <>, and <By who="AI 2" /> another one to compare</>}. An AI voice can be wrong, above all in a single word. “Not sure” marks what a check doubted.
  </p>
);

function Words({ words, ...tools }: Tools & { words: string[] }) {
  const { busy, playRecording, onTry } = tools;
  return (
    <>
      <h3>Try it</h3>
      <ul className="words">
        {words.map((word) => {
          const { meaning, recording } = GUIDE.words[word]!;
          return (
            <li key={word}>
              {recording && (
                <button className="button hear" disabled={busy} aria-label={`Hear ${word}, a person`}
                  onClick={() => playRecording(recording)}>▶ <By who="Person" /></button>
              )}
              <First word={word} beside={Boolean(recording)} {...tools} />
              {!recording && <Second word={word} {...tools} />}
              <span><Said word={word} /> <small>{meaning}</small></span>
              <button className="button" disabled={busy} aria-label={`Say ${word}`} onClick={() => onTry(word)}>Say it</button>
            </li>
          );
        })}
      </ul>
      <WhoSpeaks {...tools} />
    </>
  );
}

/** Semitones, wide enough for every example, so that all can be compared by eye. */
const SCALE: [number, number] = [-9, 8];

/** Words with their curves: the usual shape, and over it the reference voice once it was heard. */
function Examples({ words, ...tools }: Tools & { words: string[] }) {
  const { busy, onTry, describe, known } = tools;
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
              <First word={word} {...tools} />
              <Second word={word} {...tools} />
              <button className="button" disabled={busy} aria-label={`Say ${word}`} onClick={() => onTry(word)}>Say it</button>
            </div>
          </div>
        ))}
      </div>
      <p className="caption">The band is usual for native speakers. The thin line is the reference voice, once you have heard it.</p>
      <WhoSpeaks {...tools} />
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
      <p>The syllables marked “Person” come from Wikimedia Commons. They were trimmed, cleaned of noise and made equally loud.</p>
      <ul className="credit-list">
        {Object.entries(GUIDE.recordings).map(([key, one]) => (
          <li key={key}>
            <Outside to={one.page}>{withToneMark(key)}</Outside> {one.author}, <Outside to={one.licenceUrl}>{one.licence}</Outside>
          </li>
        ))}
      </ul>
      <p>
        The mouth is drawn after <Outside to="https://commons.wikimedia.org/wiki/File:Voiceless_alveolo-palatal_fricative_articulation.svg">drawings by Tavin and Nardog</Outside>,{" "}
        <Outside to="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</Outside>. We cut it, added labels, and drew the tongue for zh, ch, sh and r anew. No phonetician has checked it. Ours has the same licence.
      </p>
    </>
  );
}

const Outside = ({ to, children }: { to: string; children: ReactNode }) =>
  <a href={to} target="_blank" rel="noreferrer">{children}</a>;
