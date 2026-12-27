"""What request handlers share. Tests replace these."""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from history_engine.config import Settings
from history_engine.embedding import Embedder, FastEmbedder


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


def get_sessions() -> Callable[[], AbstractContextManager[Session]]:
    """For work that outlives the request, such as a streamed answer."""
    return lambda: Session(get_engine())
