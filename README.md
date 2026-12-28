# Repo History Engine

Answers questions about a codebase with links to its sources, and suggests which
files a new issue will need changing. It searches the repository's code and its
past pull requests, from a chat page, the command line or an AI assistant over
MCP.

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

## Setup

Needs Python 3.13, Docker Desktop (running) and, to build the chat page, Node 26.
Answering questions also needs [Ollama](https://ollama.com).

```bash
make up
```

Index a repository and its merged pull requests. The first run downloads a 640 MB
embedding model, and a large repository takes a while:

```bash
.venv/bin/history-engine index Textualize/textual
.venv/bin/history-engine fetch-history Textualize/textual
```

Then start the chat page at <http://127.0.0.1:8000>:

```bash
ollama pull qwen3.5:4b
make web
make serve
```

The command line, the MCP server and the evaluation are described in
[docs/USAGE.md](docs/USAGE.md).

## Sources of data and fonts

The evaluation examples come from public issues and pull requests of
[Textualize/textual](https://github.com/Textualize/textual) (MIT). The page uses
IBM Plex Sans and Mono (SIL Open Font License), installed from Fontsource.
