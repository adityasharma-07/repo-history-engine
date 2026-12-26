# Results

## Vector search baseline, dev split

| Examples | Count | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|
| All | 301 | 0.551 | 0.682 | 0.509 |
| Issue names a correct file | 27 | 0.704 | 0.889 | 0.611 |
| Issue names no correct file | 274 | 0.536 | 0.662 | 0.499 |

- Run: [eval/results/20261226T162613Z-dev-vector.json](../eval/results/20261226T162613Z-dev-vector.json)
- Command: `history-engine eval-run Textualize/textual --split dev`
- Commit: `5f750b1`
- Model: `jinaai/jina-embeddings-v2-base-code`, exact cosine search

Each query is an issue's original title and body, searched against the code as it
was when the issue was opened. The top 200 chunks are collapsed to files. The
correct answers are the non-test Python files the fixing pull request modified.

## Limitations

- Search latency is not reported. The machine slept during the run, so the timing
  in the run file is not reliable.
- The named-file group is small, so its difference from the rest is uncertain.
- No confidence intervals yet.
- The test split has not been run.
