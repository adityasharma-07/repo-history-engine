export type Step = {
  type: "step";
  tool: string;
  arguments: Record<string, unknown>;
  seconds: number;
  sources: string[];
  error: string | null;
};

export type Source = { id: string; url: string; text: string };

export type Answer = {
  type: "answer";
  text: string;
  cited: Source[];
  rejected: string[];
  seconds: number;
  limit: string | null;
};

export type Event = Step | Answer | { type: "error"; message: string };

export type Exchange = { question: string; answer: string };

export async function listRepos(): Promise<string[]> {
  const response = await fetch("/repos");
  if (!response.ok) throw new Error(`the server returned ${response.status}`);
  return response.json();
}

/** Calls onEvent for each line of the response as it arrives. */
export async function ask(
  repo: string,
  question: string,
  history: Exchange[],
  onEvent: (event: Event) => void,
): Promise<void> {
  const response = await fetch("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo, question, history }),
  });
  if (!response.ok || !response.body) {
    const detail = response.status === 429 ? "another question is being answered" : null;
    throw new Error(detail ?? `the server returned ${response.status}`);
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    // A chunk can end partway through a line, so keep the remainder.
    const lines = (pending + value).split("\n");
    pending = lines.pop()!;
    for (const line of lines) if (line) onEvent(JSON.parse(line));
  }
}
