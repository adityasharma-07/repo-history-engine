import json
from pathlib import Path

import pytest

from history_engine.evaluation.compare import bootstrap_interval, compare


def test_interval_of_identical_differences_has_no_width() -> None:
    assert bootstrap_interval([0.25] * 20, resamples=200) == (0.25, 0.25)


def test_interval_surrounds_the_mean_and_repeats() -> None:
    differences = [1.0, 0.0, 0.0, -1.0, 1.0, 0.0]
    low, high = bootstrap_interval(differences, resamples=500)
    assert low < sum(differences) / len(differences) < high
    assert bootstrap_interval(differences, resamples=500) == (low, high)


def save(path: Path, scores: dict[int, float]) -> Path:
    examples = [
        {"issue": i, "recall@5": s, "recall@10": s, "reciprocal_rank": s}
        for i, s in scores.items()
    ]
    path.write_text(json.dumps({"examples": examples}))
    return path


def test_compare_pairs_by_issue(tmp_path: Path) -> None:
    before = save(tmp_path / "a.json", {1: 0.0, 2: 1.0})
    after = save(tmp_path / "b.json", {2: 1.0, 1: 0.5})
    assert compare(before, after)["recall@10"][0] == 0.25
    with pytest.raises(ValueError):
        compare(before, save(tmp_path / "c.json", {1: 0.0}))
