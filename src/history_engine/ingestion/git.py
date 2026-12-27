"""Read-only access to a bare clone. Nothing is checked out or executed."""

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

REGULAR_FILE_MODES = {"100644", "100755"}


def clone_path(full_name: str) -> Path:
    return Path("data/repos") / f"{full_name}.git"


def _git(clone: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "--git-dir", str(clone), *args], check=True, capture_output=True
    ).stdout


def clone_or_fetch(url: str, clone: Path) -> None:
    if clone.exists():
        _git(clone, "fetch", "--prune", "origin", "+refs/heads/*:refs/heads/*")
    else:
        subprocess.run(["git", "clone", "--bare", "--", url, str(clone)], check=True)


def default_branch(clone: Path) -> str:
    return _git(clone, "symbolic-ref", "--short", "HEAD").decode().strip()


def resolve_commit(clone: Path, revision: str) -> str:
    """Return the full SHA of a branch, tag or commit."""
    spec = f"{revision}^{{commit}}"
    return _git(clone, "rev-parse", "--verify", "--end-of-options", spec).decode().strip()


def list_files(clone: Path, commit_sha: str) -> list[tuple[str, str]]:
    """(path, blob SHA) for every regular file. Symlinks and submodules are skipped."""
    files = []
    # -z keeps unusual file names intact.
    for entry in _git(clone, "ls-tree", "-r", "-z", commit_sha).split(b"\0"):
        if not entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        mode, _type, blob_sha = meta.decode().split()
        if mode not in REGULAR_FILE_MODES:
            continue
        try:
            path = raw_path.decode()
        except UnicodeDecodeError:
            continue
        files.append((path, blob_sha))
    return files


def read_blobs(clone: Path, blob_shas: list[str]) -> dict[str, bytes]:
    """Contents of many blobs, using one git process."""
    out = subprocess.run(
        ["git", "--git-dir", str(clone), "cat-file", "--batch"],
        input="".join(f"{sha}\n" for sha in blob_shas).encode(),
        check=True,
        capture_output=True,
    ).stdout
    blobs, position = {}, 0
    # Each record is "<sha> blob <size>\n<contents>\n".
    for sha in blob_shas:
        newline = out.index(b"\n", position)
        size = int(out[position:newline].split()[2])
        blobs[sha] = out[newline + 1 : newline + 1 + size]
        position = newline + size + 2
    return blobs


def commit_before(clone: Path, branch: str, moment: str) -> str | None:
    """Last commit on the branch's own line that is older than an ISO 8601 time."""
    out = _git(clone, "rev-list", "-1", "--first-parent", f"--before={moment}", branch)
    return out.decode().strip() or None


def is_ancestor(clone: Path, commit_sha: str, of: str) -> bool:
    """False also when the clone does not have the commit at all."""
    result = subprocess.run(
        ["git", "--git-dir", str(clone), "merge-base", "--is-ancestor", commit_sha, of],
        capture_output=True,
    )
    return result.returncode == 0


@dataclass(frozen=True)
class Blame:
    commit_sha: str
    subject: str
    lines: list[int]


def blame(clone: Path, commit_sha: str, path: str, start: int, end: int) -> list[Blame]:
    """Which commits last changed these lines, seen from the branch's own line.

    A merged branch is credited to its merge commit, which names the pull request.
    """
    out = _git(
        clone,
        "blame",
        "--first-parent",
        "--porcelain",
        "--no-textconv",
        f"-L{start},{end}",
        commit_sha,
        "--",
        path,
    )
    subjects: dict[str, str] = {}
    lines: dict[str, list[int]] = {}
    current = ""
    # Each line has a "<sha> <old> <new>" header, details the first time a commit
    # appears, then the line itself after a tab.
    for row in out.decode(errors="replace").split("\n"):
        header = re.match(r"([0-9a-f]{40}) \d+ (\d+)", row)
        if header:
            current = header[1]
            lines.setdefault(current, []).append(int(header[2]))
        elif row.startswith("summary "):
            subjects[current] = row.removeprefix("summary ")
    return [Blame(sha, subjects.get(sha, ""), found) for sha, found in lines.items()]
