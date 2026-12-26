from history_engine.evaluation.build import with_split
from history_engine.evaluation.examples import Example


def example(issue: int) -> Example:
    return Example(issue, issue, f"2024-01-0{issue}", "sha", ["a.py"], 0, False, "", "")


def test_older_half_is_dev() -> None:
    records = with_split([example(i) for i in range(1, 6)])
    assert [r["split"] for r in records] == ["dev", "dev", "test", "test", "test"]
