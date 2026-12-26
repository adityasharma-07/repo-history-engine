"""Embed the chunks of a snapshot that do not have an embedding yet."""

from collections.abc import Callable

from sqlalchemy import exists, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from history_engine.db import CodeChunk, Embedding, Repo, Snapshot, SnapshotFile
from history_engine.embedding import Embedder
from history_engine.ingestion.chunker import CHUNKER_VERSION

BATCH_SIZE = 16
OWNER_TYPE = "code_chunk"


def embed_chunks(
    session: Session,
    full_name: str,
    commit_sha: str,
    embedder: Embedder,
    report: Callable[[str], None] = lambda message: None,
) -> int:
    """Returns the number of embeddings added.

    Commits after each batch, so an interrupted run resumes where it stopped.
    """
    blobs = (
        select(SnapshotFile.blob_sha)
        .join(Snapshot, Snapshot.id == SnapshotFile.snapshot_id)
        .join(Repo, Repo.id == Snapshot.repo_id)
        .where(
            Repo.full_name == full_name,
            Snapshot.commit_sha == commit_sha,
            SnapshotFile.path.endswith(".py"),
        )
    )
    embedded = exists().where(
        Embedding.owner_type == OWNER_TYPE,
        Embedding.owner_id == CodeChunk.id,
        Embedding.model == embedder.model,
    )
    # Sorted by length: a batch is padded to its longest text, so mixing sizes
    # wastes work.
    pending = session.execute(
        select(CodeChunk.id, CodeChunk.content)
        .where(
            CodeChunk.chunker_version == CHUNKER_VERSION,
            CodeChunk.blob_sha.in_(blobs),
            ~embedded,
        )
        .order_by(func.length(CodeChunk.content), CodeChunk.id)
    ).all()

    for first in range(0, len(pending), BATCH_SIZE):
        batch = pending[first : first + BATCH_SIZE]
        vectors = embedder.embed([content for _, content in batch])
        session.execute(
            insert(Embedding).on_conflict_do_nothing(),
            [
                {
                    "owner_type": OWNER_TYPE,
                    "owner_id": chunk_id,
                    "model": embedder.model,
                    "vector": vector,
                }
                for (chunk_id, _), vector in zip(batch, vectors, strict=True)
            ],
        )
        session.commit()
        if (first // BATCH_SIZE) % 25 == 0:
            report(f"embedded {first + len(batch)}/{len(pending)}")
    return len(pending)
