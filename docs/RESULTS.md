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
- No confidence intervals yet.
- The settings are untuned starting values.
- The test split has not been run.
