"""Answer a question, sending each lookup to the browser as it happens."""

import json
import logging
import threading
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager
from dataclasses import asdict
from functools import lru_cache
from queue import Queue
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from history_engine.agent.loop import Step, Turn, answer
from history_engine.agent.model import ChatModel, ModelError, OllamaModel
from history_engine.agent.tools import Tools
from history_engine.api.deps import get_embedder, get_session, get_sessions
from history_engine.config import Settings
from history_engine.db import Repo
from history_engine.embedding import Embedder
from history_engine.ingestion import git
from history_engine.retrieval.search import RepoNotIndexed

router = APIRouter()
log = logging.getLogger(__name__)

# One local model on one laptop: a second question would only slow the first.
busy = threading.Lock()


class Exchange(BaseModel):
    question: str = Field(max_length=2000)
    answer: str = Field(max_length=20000)


class Question(BaseModel):
    repo: str = Field(pattern=r"^[\w-]+/[\w.-]+$", max_length=200)
    question: str = Field(min_length=1, max_length=2000)
    # Oldest first. The server keeps nothing between questions.
    history: list[Exchange] = Field(default_factory=list, max_length=100)


@lru_cache
def get_model() -> ChatModel:
    settings = Settings()
    return OllamaModel(
        settings.chat_model, settings.ollama_url, settings.chat_context_tokens
    )


@router.get("/repos")
def repos(session: Annotated[Session, Depends(get_session)]) -> list[str]:
    indexed = select(Repo.full_name).where(Repo.active_snapshot_id.is_not(None))
    return list(session.scalars(indexed.order_by(Repo.full_name)))


@router.post("/ask")
def ask(
    body: Question,
    sessions: Annotated[
        Callable[[], AbstractContextManager[Session]], Depends(get_sessions)
    ],
    embedder: Annotated[Embedder, Depends(get_embedder)],
    model: Annotated[ChatModel, Depends(get_model)],
) -> StreamingResponse:
    """One JSON object per line: "step" events, then an "answer" or an "error"."""
    if not busy.acquire(blocking=False):
        raise HTTPException(429, "another question is being answered")
    events: Queue[dict[str, Any] | None] = Queue()

    def step(done: Step) -> None:
        events.put({"type": "step", **asdict(done)})

    def work() -> None:
        try:
            with sessions() as session:
                clone = git.clone_path(body.repo)
                tools = Tools(session, body.repo, clone, embedder)
                history = [Turn(e.question, e.answer) for e in body.history]
                result = answer(body.question, tools, model, report=step, history=history)
                events.put({"type": "answer", **asdict(result)})
        except RepoNotIndexed:
            events.put({"type": "error", "message": "repository is not indexed"})
        except ModelError as error:
            events.put({"type": "error", "message": str(error)})
        except Exception:
            log.exception("answering failed")
            events.put({"type": "error", "message": "answering failed"})
        finally:
            busy.release()
            events.put(None)

    # A separate thread, so steps can be sent while the model is still working.
    threading.Thread(target=work, daemon=True).start()

    def lines() -> Iterator[str]:
        while (event := events.get()) is not None:
            yield json.dumps(event) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")
