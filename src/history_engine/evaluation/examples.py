"""Turn an issue and the PR that fixed it into one test example, without leaks."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from history_engine.ingestion import git


@dataclass(frozen=True)
class Example:
    issue: int
    pr: int
    created_at: str  # also the cutoff for history
    snapshot_sha: str
    gold_files: list[str]
    dropped_gold_files: int
    names_gold_file: bool
    title: str
    body: str


class Rejected(Exception):
    """The pair cannot be used. The message says why."""


def original_title(issue: dict[str, Any]) -> str:
    renames = issue["renames"]["nodes"]  # oldest first
    title: str = renames[0]["previousTitle"] if renames else issue["title"]
    return title


def original_body(issue: dict[str, Any]) -> str:
    """The body as first written. GitHub lists edits newest first."""
    edits = issue["firstEdit"]["nodes"]  # last:1, so the oldest version
    if not edits:
        return str(issue["body"])  # never edited
    if edits[0]["diff"] is None:
        raise Rejected("original body deleted")
    return str(edits[0]["diff"])


def names_a_file(text: str, paths: list[str]) -> bool:
    for path in paths:
        name = path.rsplit("/", 1)[-1]
        if path in text or (name != "__init__.py" and name in text):
            return True
    return False


def build_example(
    pair: dict[str, Any],
    issue: dict[str, Any],
    fix_commits: list[str],
    clone: Path,
    branch: str,
) -> Example:
    """fix_commits are the fixing PR's own commits and its merge commit."""
    created_at = issue["createdAt"]
    snapshot_sha = git.commit_before(clone, branch, created_at)
    if snapshot_sha is None:
        raise Rejected("no commit before the issue")
    if any(git.is_ancestor(clone, sha, snapshot_sha) for sha in fix_commits):
        raise Rejected("fix already in the code")

    paths = {path for path, _ in git.list_files(clone, snapshot_sha)}
    gold = [path for path in pair["gold_files"] if path in paths]
    if not gold:
        raise Rejected("no changed file existed yet")

    title, body = original_title(issue), original_body(issue)
    return Example(
        issue=pair["issue"],
        pr=pair["pr"],
        created_at=created_at,
        snapshot_sha=snapshot_sha,
        gold_files=gold,
        dropped_gold_files=len(pair["gold_files"]) - len(gold),
        names_gold_file=names_a_file(f"{title}\n{body}", gold),
        title=title,
        body=body,
    )
