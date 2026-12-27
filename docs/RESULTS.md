# Results

## Vector, keyword and hybrid search, dev split

301 issues.

| Search | Recall@5 | Recall@10 | MRR |
|---|---|---|---|
| Keyword | 0.463 | 0.573 | 0.414 |
| Vector | 0.551 | 0.682 | 0.509 |
| Hybrid | 0.580 | 0.692 | 0.518 |

By whether the issue names a correct file:

| Search | Named (27): R@5 | R@10 | MRR | Not named (274): R@5 | R@10 | MRR |
|---|---|---|---|---|---|---|
| Keyword | 0.593 | 0.704 | 0.467 | 0.450 | 0.561 | 0.408 |
| Vector | 0.704 | 0.889 | 0.611 | 0.536 | 0.662 | 0.499 |
| Hybrid | 0.667 | 0.852 | 0.588 | 0.571 | 0.676 | 0.512 |

- Hybrid gains little over vector. Recall@10 was higher on 35 issues and lower on
  30, so the difference of 0.010 may well be noise.
- The two searches fail on different issues. Of the 64 where vector search had no
  correct file in its top 10, keyword search had one for 28.
- For issues that name a correct file, hybrid scored below vector. There are only
  27 of them.

## How these were run

- Command: `history-engine eval-run Textualize/textual --split dev --mode <mode>`
- Commit: `681091b`
- Runs: [keyword](../eval/results/20261227T030313Z-dev-keyword.json),
  [vector](../eval/results/20261227T030432Z-dev-vector.json),
  [hybrid](../eval/results/20261227T030736Z-dev-hybrid.json)
- Vector: `jinaai/jina-embeddings-v2-base-code`, exact cosine search. Keyword:
  Postgres full-text search with `ts_rank`. Hybrid: Reciprocal Rank Fusion of the
  two (`k = 60`, 200 chunks from each).

Each query is an issue's original title and body, searched against the code as it
was when the issue was opened. The top 200 chunks are collapsed to files. The
correct answers are the non-test Python files the fixing pull request modified.

## Limitations

- Search latency is not reported. It has not been measured under controlled
  conditions.
- The named-file group is small, so its differences are uncertain.
- No confidence intervals yet.
- The keyword and fusion settings are untuned starting values.
- The test split has not been run.
