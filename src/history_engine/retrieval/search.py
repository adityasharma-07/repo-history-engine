"""Exact vector search over the chunks of one snapshot of a repo."""

from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from history_engine.db import Repo, Snapshot
from history_engine.embedding import Embedder
from history_engine.ingestion.chunker import CHUNKER_VERSION
from history_engine.ingestion.embeddings import OWNER_TYPE

# <=> is pgvector's cosine distance: 0 means the same direction. With no vector
# index, every candidate is compared, so the result is exact.
SEARCH_SQL = text(
    """
    SELECT f.path, c.symbol, c.kind, c.start_line, c.end_line, c.content,
           e.vector <=> CAST(:query AS vector) AS distance
    FROM snapshot_files f
    JOIN code_chunks c
      ON c.blob_sha = f.blob_sha AND c.chunker_version = :chunker_version
    JOIN embeddings e
      ON e.owner_type = :owner_type AND e.owner_id = c.id AND e.model = :model
    WHERE f.snapshot_id = :snapshot_id
    ORDER BY distance, f.path, c.start_line
    LIMIT :limit
    """
)


class RepoNotIndexed(LookupError):
    pass


@dataclass(frozen=True)
class SearchResult:
    path: str
    symbol: str | None
    kind: str
    start_line: int
    end_line: int
    content: str
    distance: float


def search_code(
    session: Session,
    full_name: str,
    query: str,
    embedder: Embedder,
    limit: int = 10,
    commit_sha: str | None = None,
) -> list[SearchResult]:
    """Searches the active snapshot, or the one at commit_sha."""
    wanted = select(Snapshot.id).join(Repo, Repo.id == Snapshot.repo_id)
    wanted = wanted.where(Repo.full_name == full_name)
    if commit_sha is None:
        wanted = wanted.where(Snapshot.id == Repo.active_snapshot_id)
    else:
        wanted = wanted.where(Snapshot.commit_sha == commit_sha)
    snapshot_id = session.scalar(wanted)
    if snapshot_id is None:
        raise RepoNotIndexed(full_name)
    [vector] = embedder.embed([query])
    rows = session.execute(
        SEARCH_SQL,
        {
            "query": "[" + ",".join(map(str, vector)) + "]",
            "snapshot_id": snapshot_id,
            "chunker_version": CHUNKER_VERSION,
            "owner_type": OWNER_TYPE,
            "model": embedder.model,
            "limit": limit,
        },
    )
    return [SearchResult(**row._mapping) for row in rows]
