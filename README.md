# Repo History Engine

Answers questions about why a codebase is the way it is, using its code, commits,
PRs, and issues, with links to sources.

Work in progress. Indexing and vector search work; evaluation measures a vector-search baseline.
Design choices are recorded in [docs/DECISIONS.md](docs/DECISIONS.md).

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
