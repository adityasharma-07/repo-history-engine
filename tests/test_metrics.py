import pytest

from history_engine.evaluation.metrics import recall_at_k, reciprocal_rank
from history_engine.retrieval.files import unique_files


def test_unique_files_keeps_the_best_position() -> None:
    assert unique_files(["b.py", "a.py", "b.py", "c.py", "a.py"]) == [
        "b.py",
        "a.py",
        "c.py",
    ]
    assert unique_files([]) == []


@pytest.mark.parametrize(
    ("gold", "k", "expected"),
    [
        ({"a"}, 5, 1.0),
        ({"a", "z"}, 5, 0.5),
        ({"d"}, 2, 0.0),  # outside the first k
        ({"d"}, 4, 1.0),
        ({"y", "z"}, 5, 0.0),
    ],
)
def test_recall_at_k(gold: set[str], k: int, expected: float) -> None:
    assert recall_at_k(["a", "b", "c", "d"], gold, k) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("gold", "expected"),
    [
        ({"a"}, 1.0),
        ({"c"}, 1 / 3),
        ({"d", "b"}, 1 / 2),  # only the first hit counts
        ({"z"}, 0.0),
    ],
)
def test_reciprocal_rank(gold: set[str], expected: float) -> None:
    assert reciprocal_rank(["a", "b", "c", "d"], gold) == pytest.approx(expected)
