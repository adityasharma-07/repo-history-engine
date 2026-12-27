# Repo History Engine

Given a new issue, which files are likely to need changing? This searches a
repository's code and its past pull requests to answer that, and measures how
often it is right.

## Results

Tested on 301 past issues from
[Textualize/textual](https://github.com/Textualize/textual). The correct answers
are the files that the fixing pull request modified.

| Search | Recall@5 | Recall@10 | MRR |
|---|---|---|---|
| Code, keyword | 0.463 | 0.573 | 0.414 |
| Code, vector | 0.551 | 0.682 | 0.509 |
| Code, hybrid | 0.580 | 0.692 | 0.518 |
| Past pull requests only | 0.626 | 0.710 | 0.583 |
| Hybrid code and pull requests | **0.670** | **0.797** | **0.635** |

Adding history to code search raised Recall@10 by 0.105 (95% interval 0.064 to
0.146). Adding keyword search to vector search made no clear difference.

These are development-set scores; a second set of 302 issues is held back. Each
search sees only the code and pull requests that existed when the issue was
opened. Details, limitations and failure cases are in
[docs/RESULTS.md](docs/RESULTS.md).

## How it works

- Python files are split into functions and classes with tree-sitter.
- Chunks are embedded locally and stored in Postgres with pgvector. File
  contents are keyed by git blob, so unchanged files are processed once across
  many commits.
- Keyword search uses Postgres full-text search, with identifiers split into words.
- Merged pull requests are matched to the question, and the files they changed
  become candidates.
- Rankings are combined with Reciprocal Rank Fusion.

Design choices are recorded in [docs/DECISIONS.md](docs/DECISIONS.md). Answering
"why is this code the way it is" with cited sources is not built yet.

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

Or run `make serve` and open <http://127.0.0.1:8000/docs> (`GET /search`, with `mode`).

Evaluate retrieval on past issues (the pairs file comes from
`scripts/check_repos.py --out`):

```bash
.venv/bin/history-engine eval-build Textualize/textual --pairs data/textual.json
.venv/bin/history-engine eval-index Textualize/textual
.venv/bin/history-engine eval-run Textualize/textual
```
