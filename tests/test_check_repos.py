import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from check_repos import classify, gold_files, is_test_file, names_a_gold_file  # noqa: E402


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("tests/test_core.py", True),
        ("src/pkg/test/helpers.py", True),
        ("testing/python/fixtures.py", True),
        ("conftest.py", True),
        ("src/pkg/utils_test.py", True),
        ("src/click/testing.py", False),
        ("src/pkg/testing/plugin.py", False),
        ("src/pkg/contest.py", False),
    ],
)
def test_is_test_file(path: str, expected: bool) -> None:
    assert is_test_file(path) is expected


def changed(path: str, change: str = "MODIFIED") -> dict[str, str]:
    return {"path": path, "changeType": change}


def test_gold_files_keeps_only_modified_non_test_python() -> None:
    files = [
        changed("src/a.py"),
        changed("src/new.py", "ADDED"),
        changed("src/gone.py", "DELETED"),
        changed("tests/test_a.py"),
        changed("README.md"),
    ]
    assert gold_files(files) == ["src/a.py"]


def test_names_a_gold_file_ignores_bare_init() -> None:
    assert names_a_gold_file("crash in core.py", ["src/pkg/core.py"])
    assert not names_a_gold_file("see __init__.py", ["src/pkg/__init__.py"])


def pr(**overrides: object) -> dict:
    issue = {"createdAt": "2024-01-01T00:00:00Z", "repository": {"nameWithOwner": "o/r"}}
    base = {
        "author": {"__typename": "User"},
        "mergedAt": "2024-02-01T00:00:00Z",
        "closingIssuesReferences": {"totalCount": 1, "nodes": [issue]},
        "files": {"totalCount": 1, "nodes": [changed("src/a.py")]},
    }
    return base | overrides


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({}, "usable"),
        ({"author": {"__typename": "Bot"}}, "bot author"),
        ({"closingIssuesReferences": {"totalCount": 0, "nodes": []}}, "no linked issue"),
        (
            {"closingIssuesReferences": {"totalCount": 2, "nodes": []}},
            "several linked issues",
        ),
        ({"mergedAt": "2023-01-01T00:00:00Z"}, "issue opened after merge"),
        (
            {"files": {"totalCount": 200, "nodes": [changed("src/a.py")]}},
            "over 100 files",
        ),
        (
            {
                "files": {
                    "totalCount": 6,
                    "nodes": [changed(f"s/{i}.py") for i in range(6)],
                }
            },
            "over 5 modified non-test .py",
        ),
    ],
)
def test_classify(overrides: dict, expected: str) -> None:
    assert classify(pr(**overrides), "o/r") == expected
