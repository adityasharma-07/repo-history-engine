from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from history_engine.db import HistoryItem, Repo
from history_engine.ingestion.history import embed_history, store_pulls
from history_engine.retrieval.files import Setup, rank_files
from tests.integration.helpers import NAME, commit
from tests.integration.test_search import WordEmbedder, index

CUTOFF = datetime(2024, 6, 1, tzinfo=UTC)


def pull(number: int, merged: str, title: str, *paths: str) -> dict[str, Any]:
    return {
        "number": number,
        "url": f"https://example.test/pull/{number}",
        "createdAt": "2024-01-01T00:00:00Z",
        "mergedAt": merged,
        "title": title,
        "body": "",
        "firstEdit": {"nodes": []},
        "renames": {"nodes": []},
        "files": {"nodes": [{"path": path} for path in paths]},
    }


@pytest.fixture
def indexed(session: Session, work: Path) -> Session:
    files = ["old.py", "later.py", "fix.py", "edge.py", "other.py"]
    commit(work, {name: "x = 0\n" for name in files})
    index(session, work)
    pulls = [
        pull(1, "2024-05-01T00:00:00Z", "alpha before", "old.py", "gone.py"),
        pull(2, "2024-07-01T00:00:00Z", "alpha after", "later.py"),
        pull(3, "2024-05-01T00:00:00Z", "alpha the fix", "fix.py"),
        pull(4, "2024-06-01T00:00:00Z", "alpha at the cutoff", "edge.py"),
        pull(5, "2024-05-01T00:00:00Z", "unrelated", "other.py"),
    ]
    store_pulls(session, NAME, [pulls])
    embed_history(session, NAME, WordEmbedder())
    return session


def ranked(session: Session, setup: Setup = Setup.HISTORY) -> list[str]:
    return rank_files(
        session,
        NAME,
        "alpha",
        WordEmbedder(),
        setup,
        before=CUTOFF,
        exclude=frozenset({3}),
    )


def test_only_earlier_pull_requests_and_existing_files(indexed: Session) -> None:
    # Not later.py or edge.py (merged too late), fix.py (excluded)
    # or gone.py (not in the snapshot).
    assert ranked(indexed) == ["old.py", "other.py"]


def test_combined_starts_from_the_code_and_adds_history(indexed: Session) -> None:
    assert set(ranked(indexed, Setup.HYBRID)) <= set(ranked(indexed, Setup.COMBINED))


def test_storing_twice_adds_nothing(indexed: Session) -> None:
    again = [pull(1, "2024-05-01T00:00:00Z", "alpha before", "old.py")]
    assert store_pulls(indexed, NAME, [again]) == 0
    assert embed_history(indexed, NAME, WordEmbedder()) == 0


def test_stored_text_is_the_original(session: Session, work: Path) -> None:
    index(session, work)
    edited = pull(9, "2024-05-01T00:00:00Z", "new title", "a.py")
    edited["body"] = "edited later"
    edited["firstEdit"] = {"nodes": [{"diff": "first version"}]}
    edited["renames"] = {"nodes": [{"previousTitle": "first title"}]}
    store_pulls(session, NAME, [[edited]])
    mine = select(HistoryItem).join(Repo, Repo.id == HistoryItem.repo_id)
    item = session.scalars(mine.where(Repo.full_name == NAME)).one()
    assert (item.title, item.body) == ("first title", "first version")
