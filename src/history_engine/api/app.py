"""HTTP API. Handlers stay thin and call the service functions."""

from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

from history_engine.api import ask
from history_engine.api.deps import get_embedder, get_session
from history_engine.embedding import Embedder
from history_engine.retrieval.search import Mode, RepoNotIndexed, search_code

app = FastAPI(title="Repo History Engine")
app.include_router(ask.router)


class SearchHit(BaseModel):
    path: str
    symbol: str | None
    kind: str
    start_line: int
    end_line: int
    content: str
    score: float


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


# The built page, when there is one. Mounted last so that it hides no route.
PAGE = Path("web/dist")
if PAGE.is_dir():
    app.mount("/", StaticFiles(directory=PAGE, html=True))
