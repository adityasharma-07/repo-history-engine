"""Store and embed a repo's merged pull requests."""

from collections.abc import Callable, Iterable
from datetime import datetime
from typing import Any

from sqlalchemy import exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from history_engine.db import Embedding, HistoryFile, HistoryItem, Repo
from history_engine.embedding import Embedder
from history_engine.ingestion.github import original_body, original_title

OWNER_TYPE = "history_item"
PULL_REQUEST = "pull_request"
BATCH_SIZE = 16
# A few descriptions paste whole logs, which are slow to embed and add little.
MAX_CHARS = 8000


def store_pulls(
    session: Session,
    full_name: str,
    pages: Iterable[list[dict[str, Any]]],
    report: Callable[[str], None] = lambda message: None,
) -> int:
    """Returns the number of pull requests added. Existing ones are left alone."""
    repo_id = session.scalars(select(Repo.id).where(Repo.full_name == full_name)).one()
    added = seen = 0
    for page in pages:
        for pull in page:
            item_id = session.scalar(
                insert(HistoryItem)
                .values(
                    repo_id=repo_id,
                    type=PULL_REQUEST,
                    external_id=pull["number"],
                    title=original_title(pull).replace("\0", ""),
                    body=(original_body(pull) or "").replace("\0", ""),
                    url=pull["url"],
                    created_at=datetime.fromisoformat(pull["createdAt"]),
                    merged_at=datetime.fromisoformat(pull["mergedAt"]),
                )
                .on_conflict_do_nothing()
                .returning(HistoryItem.id)
            )
            if item_id is None:
                continue
            added += 1
            files = pull["files"]["nodes"] if pull["files"] else []
            if files:
                session.execute(
                    insert(HistoryFile),
                    [{"history_item_id": item_id, "path": f["path"]} for f in files],
                )
        session.commit()
        seen += len(page)
        report(f"read {seen} pull requests")
    return added


def embed_history(
    session: Session,
    full_name: str,
    embedder: Embedder,
    report: Callable[[str], None] = lambda message: None,
) -> int:
    """Embed the items that have no embedding yet, committing after each batch."""
    embedded = exists().where(
        Embedding.owner_type == OWNER_TYPE,
        Embedding.owner_id == HistoryItem.id,
        Embedding.model == embedder.model,
    )
    rows = session.execute(
        select(HistoryItem.id, HistoryItem.title, HistoryItem.body)
        .join(Repo, Repo.id == HistoryItem.repo_id)
        .where(Repo.full_name == full_name, ~embedded)
    )
    pending = [(i, f"{title}\n\n{body}"[:MAX_CHARS]) for i, title, body in rows]
    # A batch is padded to its longest text, so group texts of similar length.
    pending.sort(key=lambda item: len(item[1]))

    for first in range(0, len(pending), BATCH_SIZE):
        batch = pending[first : first + BATCH_SIZE]
        vectors = embedder.embed([content for _, content in batch])
        session.execute(
            insert(Embedding).on_conflict_do_nothing(),
            [
                {
                    "owner_type": OWNER_TYPE,
                    "owner_id": item_id,
                    "model": embedder.model,
                    "vector": vector,
                }
                for (item_id, _), vector in zip(batch, vectors, strict=True)
            ],
        )
        session.commit()
        if (first // BATCH_SIZE) % 25 == 0:
            report(f"embedded {first + len(batch)}/{len(pending)}")
    return len(pending)
