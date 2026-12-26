"""Store the chunks for the Python files in a snapshot."""

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from history_engine.db import CodeChunk, Repo, Snapshot, SnapshotFile
from history_engine.ingestion import git
from history_engine.ingestion.chunker import CHUNKER_VERSION, chunk_source


def store_chunks(session: Session, full_name: str, commit_sha: str, clone: Path) -> int:
    """Chunk the blobs that have no chunks yet. Returns the number of rows added."""
    done = select(CodeChunk.blob_sha).where(CodeChunk.chunker_version == CHUNKER_VERSION)
    blob_shas = list(
        session.scalars(
            select(SnapshotFile.blob_sha)
            .distinct()
            .join(Snapshot, Snapshot.id == SnapshotFile.snapshot_id)
            .join(Repo, Repo.id == Snapshot.repo_id)
            .where(
                Repo.full_name == full_name,
                Snapshot.commit_sha == commit_sha,
                SnapshotFile.path.endswith(".py"),
                SnapshotFile.blob_sha.not_in(done),
            )
        )
    )
    if not blob_shas:
        return 0

    rows = []
    for blob_sha, data in git.read_blobs(clone, blob_shas).items():
        # Postgres text cannot hold NUL characters.
        source = data.decode(errors="replace").replace("\0", "\ufffd")
        for chunk in chunk_source(source):
            rows.append(
                {
                    "blob_sha": blob_sha,
                    "chunker_version": CHUNKER_VERSION,
                    "symbol": chunk.symbol,
                    "kind": chunk.kind,
                    "start_line": chunk.start_line,
                    "end_line": chunk.end_line,
                    "content": chunk.content,
                }
            )
    if not rows:
        return 0
    added = session.scalars(
        insert(CodeChunk).on_conflict_do_nothing().returning(CodeChunk.id), rows
    )
    return len(added.all())
