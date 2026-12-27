# Results

## Code search and history search, dev split

301 issues.

| Setup | Recall@5 | Recall@10 | MRR |
|---|---|---|---|
| Code, keyword | 0.463 | 0.573 | 0.414 |
| Code, vector | 0.551 | 0.682 | 0.509 |
| Code, hybrid | 0.580 | 0.692 | 0.518 |
| History only | 0.626 | 0.710 | 0.583 |
| Hybrid code and history | 0.670 | 0.797 | 0.635 |

By whether the issue names a correct file:

| Setup | Named (27): R@5 | R@10 | MRR | Not named (274): R@5 | R@10 | MRR |
|---|---|---|---|---|---|---|
| Code, keyword | 0.593 | 0.704 | 0.467 | 0.450 | 0.561 | 0.408 |
| Code, vector | 0.704 | 0.889 | 0.611 | 0.536 | 0.662 | 0.499 |
| Code, hybrid | 0.667 | 0.852 | 0.588 | 0.571 | 0.676 | 0.512 |
| History only | 0.667 | 0.741 | 0.496 | 0.622 | 0.707 | 0.591 |
| Hybrid code and history | 0.815 | 0.889 | 0.638 | 0.655 | 0.788 | 0.635 |

### History helps

Adding history to hybrid code search raised Recall@10 from 0.692 to 0.797. It was
higher on 63 issues and lower on 12. The two fail on different issues: of the 63
where hybrid code search had no correct file in its top 10, history alone had one
for 40.

### Combining the code searches barely does

Hybrid gains little over vector. Recall@10 was higher on 35 issues and lower on
30, so the difference of 0.010 may well be noise. The two still fail differently:
of the 64 issues vector search missed entirely, keyword search found a correct
file for 28.

## How certain the differences are

| Change | Recall@5 | Recall@10 | MRR |
|---|---|---|---|
| Vector to hybrid | +0.029 (-0.012 to +0.071) | +0.010 (-0.027 to +0.046) | +0.009 (-0.031 to +0.050) |
| Hybrid to code and history | +0.090 (+0.038 to +0.140) | +0.105 (+0.064 to +0.146) | +0.117 (+0.072 to +0.161) |

Each cell is the change in the average with a 95% bootstrap interval: the issues
are resampled with replacement 10,000 times, keeping each issue's two scores
together. The gain from history is well clear of zero. The gain from keyword
search is not.

Command: `history-engine eval-compare <baseline run> <other run>`, commit
`b04c9a7`.

## What still fails

Code and history together found no correct file in the top 10 for 34 of the 301
issues. Ten of them, sampled at random, grouped by the apparent cause:

| Cause | Issues | Example |
|---|---|---|
| The only answer is a package's `__init__.py` | 1287, 1945, 2916, 2982 | "Add `Rule` widget": newly added files are never counted, which leaves only the file that registers widgets |
| The symptom is in one component, the fix in code it depends on | 1934, 2188, 2385 | A scrollbar on the `Tabs` widget was fixed in `containers.py` |
| Other text in the issue outweighs the point | 2389, 2859 | A report opening with a long environment dump returned command line tools |
| The issue allows many answers | 3076 | "Remove docstrings from protocol methods", where the fix touched one widget |

Ideas these suggest, none tested: treat registration files as candidates for
requests for new components, follow imports from the files found, and strip
diagnostic reports from queries.

## How these were run

- Command: `history-engine eval-run Textualize/textual --split dev --mode <mode>`
- Commit: `89209d5`
- Runs: [keyword](../eval/results/20261227T035107Z-dev-keyword.json),
  [vector](../eval/results/20261227T035057Z-dev-vector.json),
  [hybrid](../eval/results/20261227T035923Z-dev-hybrid.json),
  [history](../eval/results/20261227T035308Z-dev-history.json),
  [combined](../eval/results/20261227T040217Z-dev-combined.json)
- Embeddings: `jinaai/jina-embeddings-v2-base-code`, exact cosine search.
- Keyword: Postgres full-text search with `ts_rank`.
- Hybrid: Reciprocal Rank Fusion of the two (`k = 60`, 200 chunks from each).
- History: the 20 most similar pull requests merged before the issue was opened,
  out of 2,311 merged pull requests.
- Combined: Reciprocal Rank Fusion of the hybrid and history file lists.

Each query is an issue's original title and body, searched against the code as it
was when the issue was opened. Code results are the top 200 chunks collapsed to
files. The correct answers are the non-test Python files the fixing pull request
modified. History uses pull request titles and bodies as first written, and never
the fixing pull request.

## Limitations

- One repository.
- Search latency is not reported. It has not been measured under controlled
  conditions.
- The named-file group is small, so its differences are uncertain.
- The intervals treat issues as independent, but many concern the same files.
- The settings are untuned starting values.
- The test split has not been run.
