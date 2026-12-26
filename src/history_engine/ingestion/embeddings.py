"""Embed the chunks of one or more snapshots that do not have an embedding yet."""

from collections.abc import Callable, Sequence

from sqlalchemy import exists, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from history_engine.db import CodeChunk, Embedding, Repo, Snapshot, SnapshotFile
from history_engine.embedding import Embedder
from history_engine.ingestion.chunker import CHUNKER_VERSION

BATCH_SIZE = 16
OWNER_TYPE = "code_chunk"

# The same function often appears unchanged in many versions of a file.
COPY_SQL = text(
    """
    WITH known AS (
        SELECT DISTINCT ON (md5(c.content)) md5(c.content) AS hash, e.vector
        FROM code_chunks c
        JOIN embeddings e
          ON e.owner_type = :owner_type AND e.owner_id = c.id AND e.model = :model
    )
    INSERT INTO embeddings (owner_type, owner_id, model, vector)
    SELECT :owner_type, c.id, :model, known.vector
    FROM code_chunks c
    JOIN known ON known.hash = md5(c.content)
    WHERE c.id = ANY(:ids)
    ON CONFLICT DO NOTHING
    """
)


def _pending(
    session: Session, full_name: str, commit_shas: Sequence[str], model: str
) -> list[tuple[int, str]]:
    blobs = (
        select(SnapshotFile.blob_sha)
        .join(Snapshot, Snapshot.id == SnapshotFile.snapshot_id)
        .join(Repo, Repo.id == Snapshot.repo_id)
        .where(
            Repo.full_name == full_name,
            Snapshot.commit_sha.in_(commit_shas),
            SnapshotFile.path.endswith(".py"),
        )
    )
    embedded = exists().where(
        Embedding.owner_type == OWNER_TYPE,
        Embedding.owner_id == CodeChunk.id,
        Embedding.model == model,
    )
    rows = session.execute(
        select(CodeChunk.id, CodeChunk.content).where(
            CodeChunk.chunker_version == CHUNKER_VERSION,
            CodeChunk.blob_sha.in_(blobs),
            ~embedded,
        )
    )
    return [(chunk_id, content) for chunk_id, content in rows]


def embed_chunks(
    session: Session,
    full_name: str,
    commit_shas: Sequence[str],
    embedder: Embedder,
    report: Callable[[str], None] = lambda message: None,
) -> int:
    """Returns the number of embeddings added.

    Commits after each batch, so an interrupted run resumes where it stopped.
    """
    pending = _pending(session, full_name, commit_shas, embedder.model)
    if not pending:
        return 0
    session.execute(
        COPY_SQL,
        {
            "owner_type": OWNER_TYPE,
            "model": embedder.model,
            "ids": [chunk_id for chunk_id, _ in pending],
        },
    )
    session.commit()

    ids_by_text: dict[str, list[int]] = {}
    for chunk_id, content in _pending(session, full_name, commit_shas, embedder.model):
        ids_by_text.setdefault(content, []).append(chunk_id)
    # A batch is padded to its longest text, so group texts of similar length.
    texts = sorted(ids_by_text, key=len)
    report(f"{len(pending)} chunks to embed, {len(texts)} distinct new texts")

    for first in range(0, len(texts), BATCH_SIZE):
        batch = texts[first : first + BATCH_SIZE]
        vectors = embedder.embed(batch)
        session.execute(
            insert(Embedding).on_conflict_do_nothing(),
            [
                {
                    "owner_type": OWNER_TYPE,
                    "owner_id": chunk_id,
                    "model": embedder.model,
                    "vector": vector,
                }
                for content, vector in zip(batch, vectors, strict=True)
                for chunk_id in ids_by_text[content]
            ],
        )
        session.commit()
        if (first // BATCH_SIZE) % 50 == 0:
            report(f"embedded {first + len(batch)}/{len(texts)}")
    return len(pending)
