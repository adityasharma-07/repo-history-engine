"""Record which files a repository had at one commit."""

from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from history_engine.db import Repo, Snapshot, SnapshotFile
from history_engine.ingestion import git


@dataclass(frozen=True)
class SnapshotResult:
    commit_sha: str
    created: bool
    file_count: int


def record_snapshot(
    session: Session, full_name: str, clone: Path, revision: str | None = None
) -> SnapshotResult:
    """Store the snapshot for a revision. Safe to run twice. The caller commits.

    With no revision, indexes the default branch and makes it the active snapshot.
    """
    branch = git.default_branch(clone)
    commit_sha = git.resolve_commit(clone, revision or branch)

    session.execute(
        insert(Repo)
        .values(full_name=full_name, default_branch=branch)
        .on_conflict_do_nothing()
    )
    repo = session.scalars(select(Repo).where(Repo.full_name == full_name)).one()

    new_id = session.scalar(
        insert(Snapshot)
        .values(repo_id=repo.id, commit_sha=commit_sha, status="ready")
        .on_conflict_do_nothing()
        .returning(Snapshot.id)
    )
    snapshot = session.scalars(
        select(Snapshot).where(
            Snapshot.repo_id == repo.id, Snapshot.commit_sha == commit_sha
        )
    ).one()

    files = git.list_files(clone, commit_sha)
    if new_id is not None and files:
        session.execute(
            insert(SnapshotFile),
            [
                {"snapshot_id": new_id, "path": path, "blob_sha": blob_sha}
                for path, blob_sha in files
            ],
        )
    if revision is None:
        repo.active_snapshot_id = snapshot.id
    session.flush()
    return SnapshotResult(commit_sha, new_id is not None, len(files))
