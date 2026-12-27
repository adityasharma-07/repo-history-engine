import { type FormEvent, useEffect, useState } from "react";

import AnswerText from "./AnswerText";
import { type Answer, type Step, ask, listRepos } from "./api";

function describe(step: Step): string {
  return Object.entries(step.arguments)
    .map(([name, value]) => `${name}: ${String(value)}`)
    .join(", ");
}

export default function App() {
  const [repos, setRepos] = useState<string[]>([]);
  const [repo, setRepo] = useState("");
  const [question, setQuestion] = useState("");
  const [steps, setSteps] = useState<Step[]>([]);
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);

  useEffect(() => {
    listRepos()
      .then((found) => {
        setRepos(found);
        setRepo(found[0] ?? "");
      })
      .catch((problem: Error) => setError(problem.message));
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSteps([]);
    setAnswer(null);
    setError("");
    setWorking(true);
    let finished = false;
    try {
      await ask(repo, question.trim(), (update) => {
        if (update.type === "step") return setSteps((all) => [...all, update]);
        finished = true;
        if (update.type === "answer") setAnswer(update);
        else setError(update.message);
      });
      if (!finished) setError("the connection closed before an answer arrived");
    } catch (problem) {
      setError((problem as Error).message);
    } finally {
      setWorking(false);
    }
  }

  return (
    <main>
      <header>
        <h1>Repo History Engine</h1>
        <p>
          Ask where something happens in a repository, or why. A local model
          searches its code and merged pull requests and links what it read. It
          can be wrong, so open the links.
        </p>
      </header>

      <div className="columns">
        <div>
          <form onSubmit={submit}>
            <label htmlFor="repo">Repository</label>
            <select id="repo" value={repo} onChange={(e) => setRepo(e.target.value)}>
              {repos.map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
            <label htmlFor="question">Question</label>
            <textarea
              id="question"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Where are CSS color values parsed?"
              maxLength={2000}
              rows={3}
            />
            <button disabled={working || !repo || !question.trim()}>
              {working ? "Looking..." : "Ask"}
            </button>
          </form>

          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}

          {answer && (
            <section className="result" aria-live="polite">
              <h2>Answer</h2>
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
            </section>
          )}
        </div>

        <aside>
          {(working || steps.length > 0) && (
            <section>
              <h2>Lookups</h2>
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
            </section>
          )}

          {answer && answer.cited.length > 0 && (
            <section>
              <h2>Sources</h2>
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
            </section>
          )}
        </aside>
      </div>
    </main>
  );
}
