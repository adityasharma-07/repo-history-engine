"""Read-only access to a bare clone. Nothing is checked out or executed."""

import subprocess
from pathlib import Path

REGULAR_FILE_MODES = {"100644", "100755"}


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
