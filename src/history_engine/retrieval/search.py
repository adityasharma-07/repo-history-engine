"""Search the chunks of one snapshot of a repo, by meaning, by words, or both."""

from dataclasses import dataclass, replace
from enum import StrEnum

from sqlalchemy import TextClause, select, text
from sqlalchemy.orm import Session

from history_engine.db import Repo, Snapshot
from history_engine.embedding import Embedder
from history_engine.ingestion.chunker import CHUNKER_VERSION
from history_engine.ingestion.embeddings import OWNER_TYPE
from history_engine.retrieval.fusion import rrf
from history_engine.retrieval.words import or_query

# How many chunks each search contributes before the two are combined.
CANDIDATES = 200

# <=> is pgvector's cosine distance: 0 means the same direction. With no vector
# index, every candidate is compared, so the result is exact.
VECTOR_SQL = text(
    """
    SELECT f.path, c.symbol, c.kind, c.start_line, c.end_line, c.content,
           1 - (e.vector <=> CAST(:query AS vector)) AS score
    FROM snapshot_files f
    JOIN code_chunks c
      ON c.blob_sha = f.blob_sha AND c.chunker_version = :chunker_version
    JOIN embeddings e
      ON e.owner_type = :owner_type AND e.owner_id = c.id AND e.model = :model
    WHERE f.snapshot_id = :snapshot_id
      AND starts_with(f.path, :path_prefix)
    ORDER BY score DESC, f.path, c.start_line
    LIMIT :limit
    """
)

# The 1 divides each rank by the log of the chunk's length, so long chunks do
# not win just by containing more words.
KEYWORD_SQL = text(
    """
    SELECT f.path, c.symbol, c.kind, c.start_line, c.end_line, c.content,
           ts_rank(c.search_vector, to_tsquery('simple', :query), 1) AS score
    FROM snapshot_files f
    JOIN code_chunks c
      ON c.blob_sha = f.blob_sha AND c.chunker_version = :chunker_version
    WHERE f.snapshot_id = :snapshot_id
      AND starts_with(f.path, :path_prefix)
      AND c.search_vector @@ to_tsquery('simple', :query)
    ORDER BY score DESC, f.path, c.start_line
    LIMIT :limit
    """
)


class Mode(StrEnum):
    VECTOR = "vector"
    KEYWORD = "keyword"
    HYBRID = "hybrid"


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
    # Higher is better. Scores from different modes cannot be compared.
    score: float


def find_snapshot(session: Session, full_name: str, commit_sha: str | None) -> int:
    """The active snapshot's id, or that of the one at commit_sha."""
    wanted = select(Snapshot.id).join(Repo, Repo.id == Snapshot.repo_id)
    wanted = wanted.where(Repo.full_name == full_name)
    if commit_sha is None:
        wanted = wanted.where(Snapshot.id == Repo.active_snapshot_id)
    else:
        wanted = wanted.where(Snapshot.commit_sha == commit_sha)
    snapshot_id = session.scalar(wanted)
    if snapshot_id is None:
        raise RepoNotIndexed(full_name)
    return snapshot_id


def search_code(
    session: Session,
    full_name: str,
    query: str,
    embedder: Embedder,
    limit: int = 10,
    commit_sha: str | None = None,
    mode: Mode = Mode.VECTOR,
    path_prefix: str = "",
) -> list[SearchResult]:
    """Searches the active snapshot, or the one at commit_sha."""
    snapshot_id = find_snapshot(session, full_name, commit_sha)

    def run(sql: TextClause, params: dict[str, object], size: int) -> list[SearchResult]:
        rows = session.execute(
            sql,
            {
                **params,
                "snapshot_id": snapshot_id,
                "chunker_version": CHUNKER_VERSION,
                "path_prefix": path_prefix,
                "limit": size,
            },
        )
        return [SearchResult(**row._mapping) for row in rows]

    def by_vector(size: int) -> list[SearchResult]:
        [vector] = embedder.embed([query])
        params: dict[str, object] = {
            "query": "[" + ",".join(map(str, vector)) + "]",
            "owner_type": OWNER_TYPE,
            "model": embedder.model,
        }
        return run(VECTOR_SQL, params, size)

    def by_keyword(size: int) -> list[SearchResult]:
        words = or_query(query)
        return run(KEYWORD_SQL, {"query": words}, size) if words else []

    if mode is Mode.VECTOR:
        return by_vector(limit)
    if mode is Mode.KEYWORD:
        return by_keyword(limit)

    size = max(limit, CANDIDATES)
    found: dict[tuple[str, int], SearchResult] = {}
    rankings = []
    for hits in (by_vector(size), by_keyword(size)):
        keys = [(hit.path, hit.start_line) for hit in hits]
        found.update(zip(keys, hits, strict=True))
        rankings.append(keys)
    return [replace(found[key], score=score) for key, score in rrf(rankings)[:limit]]
