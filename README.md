# Repo History Engine

Answers questions about why a codebase is the way it is, using its code, commits,
PRs, and issues, with links to sources.

Work in progress. Indexing and vector search work; evaluation is being built.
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

Or run `make serve` and open <http://127.0.0.1:8000/docs> (`GET /search`).
