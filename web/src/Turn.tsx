import AnswerText from "./AnswerText";
import type { Answer, Step } from "./api";

export type TurnState = {
  question: string;
  steps: Step[];
  answer?: Answer;
  error?: string;
};

function describe(step: Step): string {
  return Object.entries(step.arguments)
    .map(([name, value]) => `${name}: ${String(value)}`)
    .join(", ");
}

export default function Turn({ turn }: { turn: TurnState }) {
  const { question, steps, answer, error } = turn;
  const pending = !answer && !error;
  return (
    <article className="turn">
      <div>
        <h2 className="question">{question}</h2>
        {pending && <p className="note">Looking...</p>}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {answer && (
          <div aria-live="polite">
            <AnswerText text={answer.text} cited={answer.cited} />
            {answer.cited.length === 0 && (
              <p className="note">No sources are cited, so treat this with caution.</p>
            )}
            <p className="note">
              Took <span className="figure">{Math.round(answer.seconds)}</span> seconds.
              {answer.rejected.length > 0 &&
                ` Removed ${answer.rejected.length} citation(s) of things never read.`}
              {answer.limit && ` Stopped searching at the ${answer.limit} limit.`}
            </p>
          </div>
        )}
      </div>

      <aside>
        {steps.length > 0 && (
          <details open={pending || undefined}>
            <summary>
              {steps.length} lookup{steps.length === 1 ? "" : "s"}
            </summary>
            <ol className="steps">
              {steps.map((step, i) => (
                <li key={i}>
                  <code>{step.tool}</code> {describe(step)}
                  <span className="outcome">
                    {step.error ?? `${step.sources.length} found`}
                  </span>
                </li>
              ))}
            </ol>
          </details>
        )}
        {answer && answer.cited.length > 0 && (
          <ol className="sources">
            {answer.cited.map((source) => (
              <li key={source.id}>
                <a href={source.url} target="_blank" rel="noreferrer">
                  {source.id}
                </a>
                <details>
                  <summary>Show what was read</summary>
                  <pre>{source.text}</pre>
                </details>
              </li>
            ))}
          </ol>
        )}
      </aside>
    </article>
  );
}
