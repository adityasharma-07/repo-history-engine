"""Leakage rules, checked against a real git repo with controlled commit dates."""

from pathlib import Path
from typing import Any

import pytest

from history_engine.evaluation.examples import Rejected, build_example
from history_engine.ingestion import git
from tests.integration.helpers import commit, run_git

ISSUE_OPENED = "2024-03-01T00:00:00Z"


def dated_commit(
    work: Path, monkeypatch: pytest.MonkeyPatch, date: str, files: dict[str, str]
) -> str:
    monkeypatch.setenv("GIT_COMMITTER_DATE", date)
    commit(work, files)
    return git.resolve_commit(work / ".git", "HEAD")


def issue(body: str = "it breaks", **changes: Any) -> dict[str, Any]:
    base = {
        "createdAt": ISSUE_OPENED,
        "title": "Bug",
        "body": body,
        "firstEdit": {"nodes": []},
        "renames": {"nodes": []},
    }
    return base | changes


def pair(*gold: str) -> dict[str, Any]:
    return {"issue": 1, "pr": 2, "gold_files": list(gold)}


@pytest.fixture
def history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, str, str]:
    """A repo with one commit before the issue and the fix after it."""
    run_git(tmp_path, "init", "-b", "main")
    before = dated_commit(tmp_path, monkeypatch, "2024-02-01T00:00:00Z", {"a.py": "1\n"})
    fix = dated_commit(
        tmp_path, monkeypatch, "2024-04-01T00:00:00Z", {"a.py": "2\n", "new.py": "1\n"}
    )
    return tmp_path / ".git", before, fix


def test_code_is_from_before_the_issue(history: tuple[Path, str, str]) -> None:
    clone, before, fix = history
    example = build_example(pair("a.py", "new.py"), issue(), [fix], clone, "main")
    assert example.snapshot_sha == before
    assert example.gold_files == ["a.py"]  # new.py did not exist yet
    assert example.dropped_gold_files == 1


def test_rejected_when_the_fix_is_already_there(
    history: tuple[Path, str, str],
) -> None:
    clone, before, _ = history
    with pytest.raises(Rejected, match="fix already in the code"):
        build_example(pair("a.py"), issue(), [before], clone, "main")


def test_rejected_when_no_changed_file_existed(
    history: tuple[Path, str, str],
) -> None:
    clone, _, fix = history
    with pytest.raises(Rejected, match="no changed file existed yet"):
        build_example(pair("new.py"), issue(), [fix], clone, "main")


def test_uses_the_original_title_and_body(history: tuple[Path, str, str]) -> None:
    clone, _, fix = history
    edited = issue(
        body="Fixed in a.py",
        title="Bug in a.py",
        firstEdit={"nodes": [{"diff": "it breaks"}]},
        renames={"nodes": [{"previousTitle": "Bug"}]},
    )
    example = build_example(pair("a.py"), edited, [fix], clone, "main")
    assert (example.title, example.body) == ("Bug", "it breaks")
    assert not example.names_gold_file
