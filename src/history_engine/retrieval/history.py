"""Suggest files by finding past pull requests that resemble the question."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from history_engine.embedding import Embedder
from history_engine.ingestion.history import OWNER_TYPE

SIMILAR_PULLS = 20

# Only pull requests merged before the cutoff, and only files that exist in the
# snapshot being searched. total is how many Python files the pull request
# changed, including ones since removed.
HISTORY_SQL = text(
    """
    WITH similar_pulls AS (
        SELECT h.id, h.external_id, e.vector <=> CAST(:query AS vector) AS distance
        FROM history_items h
        JOIN repos r ON r.id = h.repo_id
        JOIN embeddings e
          ON e.owner_type = :owner_type AND e.owner_id = h.id AND e.model = :model
        WHERE r.full_name = :full_name
          AND h.merged_at < :before
          AND h.external_id <> ALL(CAST(:exclude AS integer[]))
          AND EXISTS (
              SELECT 1 FROM history_files hf
              JOIN snapshot_files f
                ON f.path = hf.path AND f.snapshot_id = :snapshot_id
              WHERE hf.history_item_id = h.id AND hf.path LIKE '%.py'
          )
        ORDER BY distance, h.external_id
        LIMIT :pulls
    ),
    ranked AS (
        SELECT *, row_number() OVER (ORDER BY distance, external_id) AS rank
        FROM similar_pulls
    )
    SELECT p.external_id, p.rank, hf.path,
           f.path IS NOT NULL AS present,
           count(*) OVER (PARTITION BY p.id) AS total
    FROM ranked p
    JOIN history_files hf ON hf.history_item_id = p.id AND hf.path LIKE '%.py'
    LEFT JOIN snapshot_files f
      ON f.path = hf.path AND f.snapshot_id = :snapshot_id
    ORDER BY p.rank, hf.path
    """
)


@dataclass(frozen=True)
class FileHit:
    path: str
    score: float
    # The pull requests that point to this file, most similar first.
    pulls: list[int]


def search_history(
    session: Session,
    full_name: str,
    query: str,
    embedder: Embedder,
    snapshot_id: int,
    before: datetime,
    exclude: frozenset[int] = frozenset(),
) -> list[FileHit]:
    """A file scores more for a closer pull request, and for a more focused one."""
    [vector] = embedder.embed([query])
    rows = session.execute(
        HISTORY_SQL,
        {
            "query": "[" + ",".join(map(str, vector)) + "]",
            "full_name": full_name,
            "snapshot_id": snapshot_id,
            "before": before,
            "exclude": list(exclude),
            "owner_type": OWNER_TYPE,
            "model": embedder.model,
            "pulls": SIMILAR_PULLS,
        },
    )
    scores: dict[str, float] = {}
    pulls: dict[str, list[int]] = {}
    for row in rows:
        if not row.present:
            continue
        scores[row.path] = scores.get(row.path, 0.0) + 1 / (row.rank * row.total)
        pulls.setdefault(row.path, []).append(row.external_id)
    ranked = sorted(scores, key=lambda path: (-scores[path], path))
    return [FileHit(path, scores[path], pulls[path]) for path in ranked]
