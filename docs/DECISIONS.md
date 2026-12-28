# Decisions

## 2026-12-24: Evaluate against the code as it was when the issue was opened

**Decision.** Each eval example searches the last default-branch commit before the
issue was opened. History uses the same cutoff. Correct answers are limited to
files that exist in that snapshot.

**Why.** It matches what a real user would have, and nothing from after the
question was asked can reach the system.

**Rejected.** The commit the fix was built on. All changed files are more likely
to exist there, but it can include changes made after the issue, which can
inflate scores.

**Known cost.** Files created or renamed between the issue and the fix drop out of
the answers, and an example with none left is unusable, so the pair counts
from the repo comparison are an upper bound.

## 2026-12-24: Target repo is Textualize/textual

**Decision.** Index and evaluate on `Textualize/textual` (MIT).

**Why.** It had the most usable issue/PR pairs (615) and the most source files
(248) of five candidates, and few of its pairs (70) have an issue that names a
correct file.

**Rejected.** `python-poetry/poetry` (close second; more issues name a correct
file). `pallets/click` and `encode/httpx` (about 20 source files, so a top-10
result covers too much of the repo). `Textualize/rich` (fewest pairs).

**Source.** `python3 scripts/check_repos.py <repo>` on all merged PRs, run
2026-12-24, before any commit existed. Source files counted from each repo's
tree at HEAD, skipping tests, docs and examples.

## 2026-12-24: Embed code with jina-embeddings-v2-base-code

**Decision.** `jinaai/jina-embeddings-v2-base-code` (Apache 2.0, 768 dimensions),
run locally as an ONNX file through FastEmbed.

**Why.** Trained on code and English, and reads up to 8,192 tokens, so chunks are
not cut off. It runs for free, and no code from the model's authors is executed.

**Rejected.** `BAAI/bge-small-en-v1.5`: much smaller and faster to run, but general
English text only and a 512-token limit.

**Known cost.** About a 640 MB download. The two models have not been compared on
search quality.

## 2026-12-25: Split the examples half dev, half test, by issue date

**Decision.** The older half is dev, the newer half is test.

**Why.** No model is being trained, so dev does not need to be large, and a larger
test set gives a less uncertain final result.

**Rejected.** 70/30: more examples to experiment on, but a shakier final number.

## 2026-12-26: Keyword search with Postgres full-text search

**Decision.** A generated `tsvector` column over each chunk's symbol and text, with
punctuation and underscores turned into spaces, camelCase names indexed whole and
in parts, and no stemming. A query matches any of its words, minus common English
ones, ranked by `ts_rank` divided by the log of the chunk length. The two searches
are combined with Reciprocal Rank Fusion (`k = 60`, 200 chunks from each).

**Why.** It needs no new service, and the column fills itself for new chunks. The
settings are the usual starting values and were not tuned.

**Rejected.** BM25, which weighs rare words more heavily than `ts_rank` does, but
needs an extension or word statistics kept by hand. Requiring every query word,
since a whole issue would then match almost nothing.

**Known cost.** A common word counts as much as a rare one.

## 2026-12-26: Use merged pull requests as the first history source

**Decision.** Embed each merged pull request's original title and body. For a new
question, take the 20 most similar ones merged before it was asked, and score each
file they changed by `1 / (rank x files changed)`, summed. Combine that file list
with hybrid code search by Reciprocal Rank Fusion.

**Why.** A pull request states what was wanted and records which files it took.
Dividing by the number of files stops sweeping refactors from crowding out focused
changes. The settings were fixed before the first run and were not tuned.

**Rejected.** Adding commits and issues at the same time, which would not show what
each contributes. Matching history to individual chunks, since pull requests only
record files.

**Known cost.** Files renamed since a pull request no longer match. Only the first
100 files of a pull request are read.

## 2026-12-27: Build answers with citations before reranking and a vector index

**Decision.** Move on to answering questions. Cross-encoder reranking and an HNSW
index are left for later, and search latency stays unreported.

**Why.** Reranking runs did not finish on this laptop, and answering questions
matters more to the project than a further retrieval gain.

**Rejected.** Finishing the retrieval comparison first.

**Known cost.** No result for reranking or approximate search. Any later retrieval
change is chosen on dev, and the test split has already been used once.

## 2026-12-27: Answer with a local model

**Decision.** `qwen3.5:4b` through Ollama, with thinking off and a 16k context.
The model and address are settings. An answer with no usable citation is sent
back once.

**Why.** It costs nothing per question, calls tools, and fits this laptop.

**Rejected.** A hosted API: likely better answers, but paid per question. The 9b
model, which takes more memory and disk.

**Known cost.** A small model can state more than its sources show.

## 2026-12-27: Stream the lookups, not the answer text

**Decision.** The page receives each lookup as it happens, then the whole answer
at once. Model output is shown as plain text apart from citations, code and bold.

**Why.** Citations are checked against what was retrieved only once the answer is
complete, so streaming the text would show ones that are later removed. The model
reads untrusted repository text, so its output must not load images or add links.

**Rejected.** Streaming tokens. A Markdown library, which renders more than is
needed here.

## 2026-12-27: Keep conversations in the browser

**Decision.** The page sends earlier questions and answers with each request. The
model gets the last four, without their citations.

**Why.** Follow-up questions work with no new tables, and a source has to be read
again before it can be cited again.

**Rejected.** Saved chats, which add storage and endpoints without changing how
questions are answered. Sending earlier lookup results, which would fill the
model's context.

**Known cost.** A refresh loses the conversation, and each follow-up searches
again.

## 2026-12-28: Offer the lookups over MCP, not an answer

**Decision.** A stdio MCP server for one repository, with the six lookups the chat
uses and `suggest_files`, which ranks files for an issue from code and history.

**Why.** The assistant calling it already has a model, so it needs evidence
rather than a second model's answer. Ranking files is the part with the strongest
measured result.

**Rejected.** A single `ask` tool. Serving over HTTP, which would need
authentication.

**Known cost.** The database has to be running locally, and whether assistants use
these tools well has not been measured.
