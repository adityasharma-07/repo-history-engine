"""Exact vector search over the chunks of a repo's active snapshot."""

from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from history_engine.db import Repo
from history_engine.embedding import Embedder
from history_engine.ingestion.chunker import CHUNKER_VERSION
from history_engine.ingestion.embeddings import OWNER_TYPE

# <=> is pgvector's cosine distance: 0 means the same direction. With no vector
# index, every candidate is compared, so the result is exact.
SEARCH_SQL = text(
    """
    SELECT f.path, c.symbol, c.kind, c.start_line, c.end_line, c.content,
           e.vector <=> CAST(:query AS vector) AS distance
    FROM repos r
    JOIN snapshot_files f ON f.snapshot_id = r.active_snapshot_id
    JOIN code_chunks c
      ON c.blob_sha = f.blob_sha AND c.chunker_version = :chunker_version
    JOIN embeddings e
      ON e.owner_type = :owner_type AND e.owner_id = c.id AND e.model = :model
    WHERE r.full_name = :full_name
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
) -> list[SearchResult]:
    active = session.scalar(
        select(Repo.active_snapshot_id).where(Repo.full_name == full_name)
    )
    if active is None:
        raise RepoNotIndexed(full_name)
    [vector] = embedder.embed([query])
    rows = session.execute(
        SEARCH_SQL,
        {
            "query": "[" + ",".join(map(str, vector)) + "]",
            "full_name": full_name,
            "chunker_version": CHUNKER_VERSION,
            "owner_type": OWNER_TYPE,
            "model": embedder.model,
            "limit": limit,
        },
    )
    return [SearchResult(**row._mapping) for row in rows]
