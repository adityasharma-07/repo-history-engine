import type { Source } from "./api";

// Citations, code and **bold**. Anything else stays plain text: the model reads
// untrusted repository content, so its output is never treated as HTML or
// allowed to load images or add links of its own.
const MARKUP =
  /(```[\s\S]*?```|\[(?:pr|code|commit):[^\[\]]+\]|`[^`\n]+`|\*\*[^*\n]+\*\*)/;

export default function AnswerText({ text, cited }: { text: string; cited: Source[] }) {
  const numbers = new Map(cited.map((source, i) => [`[${source.id}]`, i]));
  return (
    <div className="answer">
      {text.split(MARKUP).map((part, i) => {
        const n = numbers.get(part);
        if (n !== undefined) {
          const source = cited[n];
          // Models write "pull request [pr:12]", which a bare footnote number garbles.
          const pull = source.id.startsWith("pr:");
          return (
            <a
              key={i}
              className={pull ? "figure" : "cite"}
              href={source.url}
              title={source.id}
              target="_blank"
              rel="noreferrer"
            >
              {pull ? `#${source.id.slice(3)}` : n + 1}
            </a>
          );
        }
        if (part.length > 6 && part.startsWith("```") && part.endsWith("```"))
          return <pre key={i}>{part.slice(3, -3).replace(/^\w*\n/, "").trimEnd()}</pre>;
        if (part.length > 2 && part.startsWith("`") && part.endsWith("`"))
          return <code key={i}>{part.slice(1, -1)}</code>;
        if (part.length > 4 && part.startsWith("**") && part.endsWith("**"))
          return <strong key={i}>{part.slice(2, -2)}</strong>;
        return part;
      })}
    </div>
  );
}
