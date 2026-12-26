from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from history_engine.db import (
    CodeChunk,
    Repo,
    Snapshot,
    SnapshotFile,
)
from history_engine.ingestion.chunks import store_chunks
from history_engine.ingestion.snapshot import record_snapshot
from tests.integration.helpers import NAME, commit


def files_at(session: Session, commit_sha: str) -> dict[str, str]:
    rows = session.execute(
        select(SnapshotFile.path, SnapshotFile.blob_sha)
        .join(Snapshot, Snapshot.id == SnapshotFile.snapshot_id)
        .join(Repo, Repo.id == Snapshot.repo_id)
        .where(Repo.full_name == NAME, Snapshot.commit_sha == commit_sha)
    )
    return {path: blob_sha for path, blob_sha in rows}


def count(session: Session, table: type) -> int:
    return session.scalar(select(func.count()).select_from(table)) or 0


def test_indexing_twice_adds_nothing(session: Session, work: Path) -> None:
    first = record_snapshot(session, NAME, work / ".git")
    tables = (Repo, Snapshot, SnapshotFile)
    before = [count(session, t) for t in tables]
    second = record_snapshot(session, NAME, work / ".git")
    assert (first.created, second.created) == (True, False)
    assert [count(session, t) for t in tables] == before


def test_unchanged_files_keep_their_blob_sha(session: Session, work: Path) -> None:
    old = record_snapshot(session, NAME, work / ".git")
    commit(work, {"a.py": "a = 2\n"})
    new = record_snapshot(session, NAME, work / ".git")

    before, after = files_at(session, old.commit_sha), files_at(session, new.commit_sha)
    assert set(before) == {"a.py", "b.py"}  # the symlink is skipped
    assert before["a.py"] != after["a.py"]
    assert before["b.py"] == after["b.py"]


def test_indexing_an_old_commit_keeps_the_active_snapshot(
    session: Session, work: Path
) -> None:
    old = record_snapshot(session, NAME, work / ".git")
    commit(work, {"a.py": "a = 2\n"})
    new = record_snapshot(session, NAME, work / ".git")
    record_snapshot(session, NAME, work / ".git", old.commit_sha)

    active = session.scalar(
        select(Snapshot.commit_sha)
        .join(Repo, Repo.active_snapshot_id == Snapshot.id)
        .where(Repo.full_name == NAME)
    )
    assert active == new.commit_sha


def test_chunks_are_stored_once_per_blob(session: Session, work: Path) -> None:
    source = "def only_in_this_test():\n    return 'chunk-test'\n"
    commit(work, {"c.py": source, "copy.py": source, "notes.txt": "not python\n"})
    result = record_snapshot(session, NAME, work / ".git")
    before = count(session, CodeChunk)

    store_chunks(session, NAME, result.commit_sha, work / ".git")
    blob_sha = files_at(session, result.commit_sha)["c.py"]
    symbols = session.scalars(
        select(CodeChunk.symbol).where(CodeChunk.blob_sha == blob_sha)
    ).all()
    assert symbols == ["only_in_this_test"]  # c.py and copy.py share it
    assert count(session, CodeChunk) > before
    assert store_chunks(session, NAME, result.commit_sha, work / ".git") == 0
