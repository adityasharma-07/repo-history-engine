# Repo History Engine

Given a new issue, which files are likely to need changing? This searches a
repository's code and its past pull requests to answer that, and measures how
often it is right.

## Results

Tested on 302 past issues from
[Textualize/textual](https://github.com/Textualize/textual) that were held back
while building. The correct answers are the files that the fixing pull request
modified.

| Search | Recall@5 | Recall@10 | MRR |
|---|---|---|---|
| Code, keyword | 0.300 | 0.371 | 0.253 |
| Code, vector | 0.444 | 0.543 | 0.390 |
| Code, hybrid | 0.408 | 0.534 | 0.324 |
| Past pull requests only | 0.604 | 0.704 | **0.577** |
| Hybrid code and pull requests | 0.590 | **0.706** | 0.514 |

- Adding history to code search raised Recall@10 by 0.172 (95% interval 0.125 to
  0.218).
- Past pull requests alone did as well as code and pull requests together, and
  ranked the first correct file higher.
- Adding keyword search to vector search did not help.

On the 301 development issues, code search scored higher (hybrid Recall@10 0.692)
and combining it with history reached 0.797. Each search sees only the code and
pull requests that existed when the issue was opened. Both sets of results,
limitations and failure cases are in [docs/RESULTS.md](docs/RESULTS.md).

On 25 questions about why the code is as it is, a model given one search answered
17 of 20 answerable ones correctly; letting it choose its own searches got 10, at
about seven times the tokens.

## How it works

- Python files are split into functions and classes with tree-sitter.
- Chunks are embedded locally and stored in Postgres with pgvector. File
  contents are keyed by git blob, so unchanged files are processed once across
  many commits.
- Keyword search uses Postgres full-text search, with identifiers split into words.
- Merged pull requests are matched to the question, and the files they changed
  become candidates.
- Rankings are combined with Reciprocal Rank Fusion.

Design choices are recorded in [docs/DECISIONS.md](docs/DECISIONS.md).

## Not done yet

- Only merged pull requests are searched as history, not commits or issues.
- No reranking or vector index, and search latency is not reported.
- The index does not update itself when the repository changes.

## Setup

Needs Python 3.13 and Docker Desktop (running).

```bash
make up
```

Then:

```bash
make test   # needs the database from `make up`
make lint   # ruff and mypy
make down   # stop the database
```

Index a repository (clones into `data/`, which git ignores, and on first use
downloads a 640 MB embedding model there):

```bash
.venv/bin/history-engine index Textualize/textual
```

Search the indexed code:

```bash
.venv/bin/history-engine search Textualize/textual "parse CSS color values"
```

`--mode` picks how to search: `vector` (by meaning, the default), `keyword`
(Postgres full-text search) or `hybrid` (both, combined with Reciprocal Rank
Fusion). `eval-run` takes the same option.

Past merged pull requests can also point to the files worth changing:

```bash
.venv/bin/history-engine fetch-history Textualize/textual
.venv/bin/history-engine files Textualize/textual "key bindings ignored in modal screens"
```

`files` lists files rather than chunks. Its `--setup` is `combined` (code search
and history, the default), `history`, or one of the search modes. `eval-run
--mode` accepts the same values.

Ask a question and get an answer with links to its sources. This needs
[Ollama](https://ollama.com) running and the model pulled (about 4 GB):

```bash
ollama pull qwen3.5:4b
.venv/bin/history-engine ask Textualize/textual "where are CSS color values parsed?"
```

The model searches the code and pull requests in a loop, then answers. Citations
of anything it did not retrieve are removed. A citation shows the source was
read, not that it supports the claim.

On 25 graded questions this loop did worse than searching once and answering: 10
of 20 answerable questions correct against 17. Details are in
[docs/RESULTS.md](docs/RESULTS.md).

There is also a web page where you can chat about a repository, asking
follow-ups and watching each lookup as it happens. Conversations are not saved. It was built with Node 26:

```bash
make web
```

Then run `make serve` and open <http://127.0.0.1:8000>. The API is described at
<http://127.0.0.1:8000/docs>. To work on the page itself, run `npm run dev` in
`web/` alongside `make serve`.

The same lookups are available to an AI assistant through an
[MCP](https://modelcontextprotocol.io) server. It offers seven read-only tools,
including `suggest_files`, which takes an issue and ranks the files to change.
The assistant's own model writes the answer, so Ollama is not needed, and what
the tools return is sent to that assistant's provider. With the database running
and a repository indexed, add it to Claude Code from this folder:

```bash
claude mcp add history-engine -- "$PWD/.venv/bin/history-engine" mcp Textualize/textual
```

Evaluate retrieval on past issues (the pairs file comes from
`scripts/check_repos.py --out`):

```bash
.venv/bin/history-engine eval-build Textualize/textual --pairs data/textual.json
.venv/bin/history-engine eval-index Textualize/textual
.venv/bin/history-engine eval-run Textualize/textual
```

## Sources of data and fonts

The evaluation examples come from public issues and pull requests of
[Textualize/textual](https://github.com/Textualize/textual) (MIT). The page uses
IBM Plex Sans and Mono (SIL Open Font License), installed from Fontsource.
