"""Compare two saved runs on the same examples, with a bootstrap interval."""

import json
import random
from collections.abc import Sequence
from pathlib import Path
from statistics import mean, quantiles

RESAMPLES = 10_000
SEED = 0
METRICS = ("recall@5", "recall@10", "reciprocal_rank")


def bootstrap_interval(
    differences: Sequence[float], resamples: int = RESAMPLES, seed: int = SEED
) -> tuple[float, float]:
    """95% interval for the mean, from resampling the examples with replacement."""
    generator = random.Random(seed)
    size = len(differences)
    means = [mean(generator.choices(differences, k=size)) for _ in range(resamples)]
    # With n=40 the first and last cut points are the 2.5th and 97.5th percentiles.
    cuts = quantiles(means, n=40)
    return cuts[0], cuts[-1]


def compare(baseline: Path, other: Path) -> dict[str, tuple[float, float, float]]:
    """For each metric: other minus baseline, and the interval's two ends.

    Differences are taken issue by issue, so that hard issues affect both sides
    alike.
    """
    before, after = (
        {e["issue"]: e for e in json.loads(path.read_text())["examples"]}
        for path in (baseline, other)
    )
    if before.keys() != after.keys():
        raise ValueError("the runs cover different examples")
    result = {}
    for metric in METRICS:
        differences = [after[i][metric] - before[i][metric] for i in sorted(before)]
        result[metric] = (mean(differences), *bootstrap_interval(differences))
    return result
