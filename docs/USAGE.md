# Usage

Start the database with `make up`. `make test` needs it running, `make lint` runs
ruff and mypy, and `make down` stops it.

## Command line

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
[RESULTS.md](RESULTS.md).

## Chat page

Run `make web`, then `make serve`, and open <http://127.0.0.1:8000>. Each lookup
is shown as it happens. Conversations are not saved. The API is described at
<http://127.0.0.1:8000/docs>. To work on the page itself, run `npm run dev` in
`web/` alongside `make serve`.

## MCP server

The same lookups are available to an AI assistant through an
[MCP](https://modelcontextprotocol.io) server. It offers seven read-only tools,
including `suggest_files`, which takes an issue and ranks the files to change.
The assistant's own model writes the answer, so Ollama is not needed, and what
the tools return is sent to that assistant's provider. With the database running
and a repository indexed, add it to Claude Code from this folder:

```bash
claude mcp add history-engine -- "$PWD/.venv/bin/history-engine" mcp Textualize/textual
```

## Evaluation

Evaluate retrieval on past issues (the pairs file comes from
`scripts/check_repos.py --out`):

```bash
.venv/bin/history-engine eval-build Textualize/textual --pairs data/textual.json
.venv/bin/history-engine eval-index Textualize/textual
.venv/bin/history-engine eval-run Textualize/textual
```
