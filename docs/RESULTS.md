# Results

## Test split

302 issues, newer than the dev issues and not used while building. Run once.

| Setup | Recall@5 | Recall@10 | MRR |
|---|---|---|---|
| Code, keyword | 0.300 | 0.371 | 0.253 |
| Code, vector | 0.444 | 0.543 | 0.390 |
| Code, hybrid | 0.408 | 0.534 | 0.324 |
| History only | 0.604 | 0.704 | 0.577 |
| Hybrid code and history | 0.590 | 0.706 | 0.514 |

By whether the issue names a correct file:

| Setup | Named (39): R@5 | R@10 | MRR | Not named (263): R@5 | R@10 | MRR |
|---|---|---|---|---|---|---|
| Code, keyword | 0.424 | 0.539 | 0.338 | 0.281 | 0.346 | 0.241 |
| Code, vector | 0.499 | 0.650 | 0.459 | 0.436 | 0.527 | 0.380 |
| Code, hybrid | 0.549 | 0.620 | 0.441 | 0.387 | 0.521 | 0.306 |
| History only | 0.563 | 0.651 | 0.561 | 0.610 | 0.712 | 0.579 |
| Hybrid code and history | 0.572 | 0.727 | 0.557 | 0.592 | 0.703 | 0.508 |

| Change | Recall@5 | Recall@10 | MRR |
|---|---|---|---|
| Vector to hybrid | -0.036 (-0.087 to +0.013) | -0.009 (-0.057 to +0.037) | -0.067 (-0.105 to -0.027) |
| Hybrid to code and history | +0.182 (+0.134 to +0.230) | +0.172 (+0.125 to +0.218) | +0.190 (+0.156 to +0.226) |
| History only to code and history | -0.014 (-0.052 to +0.023) | +0.002 (-0.035 to +0.040) | -0.063 (-0.100 to -0.024) |

Intervals are computed as described under "How certain the differences are".

- Adding history to code search helps, by more than on dev.
- Code search does much worse than on dev (hybrid Recall@10 0.534, against 0.692),
  while history search holds (0.704, against 0.710). The cause has not been
  investigated.
- Adding code search to history does not improve Recall, and it lowers MRR. The
  gain from combining them that dev suggested did not appear.
- Hybrid code search ranks worse than vector search alone by MRR.

Nothing was changed in response to these results.

- Command: `history-engine eval-run Textualize/textual --split test --mode <mode>`
- Commit: `a39d782`
- Runs: [keyword](../eval/results/20261227T053447Z-test-keyword.json),
  [vector](../eval/results/20261227T052507Z-test-vector.json),
  [hybrid](../eval/results/20261227T055633Z-test-hybrid.json),
  [history](../eval/results/20261227T060353Z-test-history.json),
  [combined](../eval/results/20261227T063423Z-test-combined.json)

## Answering "why" questions

25 questions, 20 that the repository answers and 5 that it does not, asked of
`qwen3.5:4b` two ways. The loop lets the model choose its own lookups. Single
search runs one code and one history search on the question, then answers.

| | Loop | Single search |
|---|---|---|
| Correct, of 20 answerable | 10 (2 partly) | 17 (1 partly) |
| Declined, of 5 unanswerable | 3 | 5 |
| Fully supported by its links, of 25 | 10 | 10 |
| Not supported, of 25 | 10 | 2 |
| Seconds per question, average | 26 | 10 |
| Tokens per question, average | 16,414 | 2,400 |

Single search answers more questions correctly: a difference of 0.35 in the share
graded `yes` (95% bootstrap interval 0.15 to 0.55, partly counted as not). The
model doing its own searching made answers worse, slower and more costly. Why has
not been investigated. The chat still uses the loop.

- Commands: `history-engine why-run Textualize/textual`, then
  `history-engine why-score <file>`
- Run: [answers](../eval/results/20261227T175826Z-why.json),
  [grades](../eval/why_sheet.md), [questions](../eval/why_questions.json)
- The run was made before its code was committed. The file records a hash of each
  source file; only the scoring code changed afterwards.
- Grades were drafted against the cited sources and then reviewed one by one, with
  the two versions unlabelled. There was no independent grader.
- The questions were written from pull requests that state a reason, which likely
  favors searching with the whole question, and many name the class or function
  involved.
- One repository, one small model, one run.
- Question 6 is wrongly worded: it asks about dismissing a dropdown, while its
  reference answer is about choosing an option. Without it, single search scores
  16 of 19 and the loop 10 of 19.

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

## How the dev results were run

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
- The sections on failures and overlap between searches use dev issues only.
