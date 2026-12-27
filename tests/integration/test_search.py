from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from history_engine.api.app import app
from history_engine.api.deps import get_embedder, get_session
from history_engine.db import EMBEDDING_DIM
from history_engine.ingestion import git
from history_engine.ingestion.chunks import store_chunks
from history_engine.ingestion.embeddings import embed_chunks
from history_engine.ingestion.snapshot import record_snapshot
from history_engine.retrieval.search import Mode, RepoNotIndexed, search_code
from tests.integration.helpers import NAME, commit


class WordEmbedder:
    """Points text mentioning "alpha" one way and everything else another."""

    model = "word-model-for-tests"

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        rest = [0.0] * (EMBEDDING_DIM - 2)
        return [[1.0, 0.0, *rest] if "alpha" in t else [0.0, 1.0, *rest] for t in texts]


def index(session: Session, work: Path) -> None:
    result = record_snapshot(session, NAME, work / ".git")
    store_chunks(session, NAME, result.commit_sha, work / ".git")
    embed_chunks(session, NAME, [result.commit_sha], WordEmbedder())


@pytest.fixture
def indexed(session: Session, work: Path) -> Session:
    commit(
        work,
        {
            "one.py": "def alpha_search_test():\n    return 1\n",
            "two.py": "x = 0\n\n\ndef beta_search_test():\n    return 2\n",
        },
    )
    index(session, work)
    return session


def test_closest_chunk_comes_first(indexed: Session) -> None:
    first = search_code(indexed, NAME, "alpha", WordEmbedder())[0]
    assert (first.path, first.symbol) == ("one.py", "alpha_search_test")
    assert (first.start_line, first.end_line) == (1, 2)
    assert first.score == pytest.approx(1)


def test_deleted_files_are_not_returned(indexed: Session, work: Path) -> None:
    (work / "one.py").unlink()
    commit(work, {})
    index(indexed, work)
    paths = {hit.path for hit in search_code(indexed, NAME, "alpha", WordEmbedder())}
    assert "one.py" not in paths
    assert "two.py" in paths


def test_an_older_snapshot_cannot_return_later_code(indexed: Session, work: Path) -> None:
    cutoff = git.resolve_commit(work / ".git", "HEAD")
    commit(work, {"later.py": "def alpha_added_later():\n    return 3\n"})
    index(indexed, work)

    now = search_code(indexed, NAME, "alpha", WordEmbedder())
    then = search_code(indexed, NAME, "alpha", WordEmbedder(), commit_sha=cutoff)
    assert "later.py" in {hit.path for hit in now}
    assert "later.py" not in {hit.path for hit in then}


@pytest.mark.parametrize("mode", Mode)
def test_every_mode_stays_within_the_snapshot(
    indexed: Session, work: Path, mode: Mode
) -> None:
    cutoff = git.resolve_commit(work / ".git", "HEAD")
    commit(work, {"later.py": "def alpha_added_later():\n    return 3\n"})
    index(indexed, work)

    def paths(commit_sha: str | None) -> set[str]:
        hits = search_code(
            indexed, NAME, "alpha", WordEmbedder(), commit_sha=commit_sha, mode=mode
        )
        return {hit.path for hit in hits}

    assert "later.py" in paths(None)
    assert "later.py" not in paths(cutoff)


@pytest.mark.parametrize(
    "query", ["beta_search_test", "Why does betaSearch fail?", "beta.search()"]
)
def test_keyword_search_matches_parts_of_names(indexed: Session, query: str) -> None:
    hits = search_code(indexed, NAME, query, WordEmbedder(), mode=Mode.KEYWORD)
    assert hits[0].symbol == "beta_search_test"


def test_keyword_search_splits_camel_case(indexed: Session, work: Path) -> None:
    commit(work, {"camel.py": "def getHTTPResponseCode():\n    return 200\n"})
    index(indexed, work)
    for query in ("response code", "getHTTPResponseCode", "http"):
        hits = search_code(indexed, NAME, query, WordEmbedder(), mode=Mode.KEYWORD)
        assert [hit.path for hit in hits] == ["camel.py"]


def test_keyword_query_with_nothing_to_search_for(indexed: Session) -> None:
    assert (
        search_code(indexed, NAME, "the (?) & | !", WordEmbedder(), mode=Mode.KEYWORD)
        == []
    )


def test_unknown_repo(session: Session) -> None:
    with pytest.raises(RepoNotIndexed):
        search_code(session, "nobody/nothing", "alpha", WordEmbedder())


@pytest.fixture
def client(indexed: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: indexed
    app.dependency_overrides[get_embedder] = WordEmbedder
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_api(client: TestClient) -> None:
    response = client.get("/search", params={"repo": NAME, "q": "alpha", "limit": 1})
    assert response.status_code == 200
    assert [hit["symbol"] for hit in response.json()] == ["alpha_search_test"]
    missing = client.get("/search", params={"repo": "nobody/nothing", "q": "a"})
    assert missing.status_code == 404
    bad = client.get("/search", params={"repo": NAME, "q": "a", "limit": 0})
    assert bad.status_code == 422
