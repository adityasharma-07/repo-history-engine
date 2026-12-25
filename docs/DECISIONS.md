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
the answers, and an example with none left is unusable, so the Stage 0 pair
counts are an upper bound.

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
