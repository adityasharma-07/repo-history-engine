"""Rank the files relevant to a question, from the code, the history, or both."""

from collections.abc import Iterable
from datetime import datetime
from enum import StrEnum

from sqlalchemy.orm import Session

from history_engine.embedding import Embedder
from history_engine.retrieval.fusion import rrf
from history_engine.retrieval.history import search_history
from history_engine.retrieval.search import Mode, find_snapshot, search_code

# Enough chunks that collapsing them to files still leaves at least ten.
CHUNK_POOL = 200


class Setup(StrEnum):
    VECTOR = "vector"
    KEYWORD = "keyword"
    HYBRID = "hybrid"
    HISTORY = "history"
    # Hybrid code search and history, fused.
    COMBINED = "combined"


def unique_files(paths: Iterable[str]) -> list[str]:
    """Chunk results to files: each file takes the rank of its best chunk."""
    return list(dict.fromkeys(paths))


def rank_files(
    session: Session,
    full_name: str,
    query: str,
    embedder: Embedder,
    setup: Setup,
    *,
    before: datetime,
    commit_sha: str | None = None,
    exclude: frozenset[int] = frozenset(),
) -> list[str]:
    """History from `before` onwards, and the excluded pull requests, are ignored."""

    def code(mode: Mode) -> list[str]:
        hits = search_code(
            session, full_name, query, embedder, CHUNK_POOL, commit_sha, mode
        )
        return unique_files(hit.path for hit in hits)

    def history() -> list[str]:
        snapshot_id = find_snapshot(session, full_name, commit_sha)
        hits = search_history(
            session, full_name, query, embedder, snapshot_id, before, exclude
        )
        return [hit.path for hit in hits]

    if setup is Setup.HISTORY:
        return history()
    if setup is Setup.COMBINED:
        return [path for path, _ in rrf([code(Mode.HYBRID), history()])]
    return code(Mode(setup.value))
