"""HTTP API. Handlers stay thin and call the service functions."""

from collections.abc import Iterator
from dataclasses import asdict
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from history_engine.config import Settings
from history_engine.embedding import Embedder, FastEmbedder
from history_engine.retrieval.search import Mode, RepoNotIndexed, search_code

app = FastAPI(title="Repo History Engine")


class SearchHit(BaseModel):
    path: str
    symbol: str | None
    kind: str
    start_line: int
    end_line: int
    content: str
    score: float


@lru_cache
def get_engine() -> Engine:
    return create_engine(Settings().database_url)


@lru_cache
def get_embedder() -> Embedder:
    """Loading the model is slow, so it happens once."""
    return FastEmbedder()


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session


@app.get("/search")
def search(
    repo: str,
    q: Annotated[str, Query(min_length=1, max_length=8000)],
    session: Annotated[Session, Depends(get_session)],
    embedder: Annotated[Embedder, Depends(get_embedder)],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    mode: Mode = Mode.VECTOR,
) -> list[SearchHit]:
    try:
        results = search_code(session, repo, q, embedder, limit, mode=mode)
    except RepoNotIndexed:
        raise HTTPException(404, "repository is not indexed") from None
    return [SearchHit(**asdict(result)) for result in results]
