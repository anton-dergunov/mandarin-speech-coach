import { type Attempt, columnsOf, differs, nothingHeard } from "./comparison";

interface Props {
  attempts: Attempt[];
  current: number;
  onChoose(index: number): void;
}

export function Attempts({ attempts, current, onChoose }: Props) {
  if (!attempts.length) return <p className="caption">Your attempts will be listed here.</p>;
  return (
    <section>
      <h3>Attempts</h3>
      {attempts.map(({ analysis }, index) => {
        const different = columnsOf([], analysis).map(differs);
        const count = different.filter(Boolean).length;
        const summary = nothingHeard(analysis) ? "nothing heard"
          : count ? `${count} ${count === 1 ? "differs" : "differ"}` : "as expected";
        return (
          <button key={index} className="attempt" aria-pressed={index === current}
            onClick={() => onChoose(index)}>
            <span>{index + 1}</span>
            <span className="dots" aria-hidden>
              {different.map((one, at) => <i key={at} className={one ? "different" : ""} />)}
            </span>
            <span>{summary}</span>
          </button>
        );
      }).reverse()}
    </section>
  );
}
