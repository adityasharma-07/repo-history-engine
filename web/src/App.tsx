import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from "react";

import Turn, { type TurnState } from "./Turn";
import { ask, listRepos } from "./api";

export default function App() {
  const [repos, setRepos] = useState<string[]>([]);
  const [repo, setRepo] = useState("");
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<TurnState[]>([]);
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);
  const latest = useRef<HTMLDivElement>(null);

  useEffect(() => {
    listRepos()
      .then((found) => {
        setRepos(found);
        setRepo(found[0] ?? "");
      })
      .catch((problem: Error) => setError(problem.message));
  }, []);

  // Only when a question is added, so reading back is not interrupted.
  useEffect(() => {
    latest.current?.scrollIntoView({ block: "start" });
  }, [turns.length]);

  function updateLast(change: (turn: TurnState) => TurnState) {
    setTurns((all) => [...all.slice(0, -1), change(all[all.length - 1])]);
  }

  async function submit(event?: FormEvent) {
    event?.preventDefault();
    const asked = question.trim();
    if (working || !repo || !asked) return;
    const history = turns.flatMap((turn) =>
      turn.answer ? [{ question: turn.question, answer: turn.answer.text }] : [],
    );
    setTurns((all) => [...all, { question: asked, steps: [] }]);
    setQuestion("");
    setWorking(true);
    let finished = false;
    try {
      await ask(repo, asked, history, (update) => {
        if (update.type === "step")
          return updateLast((turn) => ({ ...turn, steps: [...turn.steps, update] }));
        finished = true;
        updateLast((turn) =>
          update.type === "answer"
            ? { ...turn, answer: update }
            : { ...turn, error: update.message },
        );
      });
      if (!finished) throw new Error("the connection closed before an answer arrived");
    } catch (problem) {
      updateLast((turn) => ({ ...turn, error: (problem as Error).message }));
    } finally {
      setWorking(false);
    }
  }

  function sendOnEnter(event: KeyboardEvent) {
    // Enter also confirms a word in Chinese and Japanese input methods.
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    submit();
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
        <div className="controls">
          <label htmlFor="repo">Repository</label>
          <select
            id="repo"
            value={repo}
            onChange={(e) => setRepo(e.target.value)}
            disabled={turns.length > 0}
          >
            {repos.map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
          {turns.length > 0 && (
            <button type="button" className="plain" onClick={() => setTurns([])} disabled={working}>
              New chat
            </button>
          )}
        </div>
      </header>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {turns.map((turn, i) => (
        <div key={i} ref={i === turns.length - 1 ? latest : undefined}>
          <Turn turn={turn} />
        </div>
      ))}

      <form onSubmit={submit}>
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={sendOnEnter}
          placeholder={turns.length ? "Ask a follow-up" : "Where are CSS color values parsed?"}
          aria-label="Question"
          maxLength={2000}
          rows={2}
        />
        <button disabled={working || !repo || !question.trim()}>Ask</button>
      </form>
    </main>
  );
}
