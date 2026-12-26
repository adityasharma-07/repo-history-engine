# Repo History Engine

Answers questions about why a codebase is the way it is, using its code, commits,
PRs, and issues, with links to sources.

Work in progress.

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

Index a repository (clones into `data/`, which git ignores):

```bash
.venv/bin/history-engine index Textualize/textual
```
