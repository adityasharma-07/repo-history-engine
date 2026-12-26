from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from history_engine.config import Settings
from tests.integration.helpers import commit, run_git


@pytest.fixture
def session() -> Iterator[Session]:
    """Everything a test writes is rolled back."""
    engine = create_engine(Settings().database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()
    engine.dispose()


@pytest.fixture
def work(tmp_path: Path) -> Path:
    run_git(tmp_path, "init", "-b", "main")
    (tmp_path / "link.py").symlink_to("a.py")
    commit(tmp_path, {"a.py": "a = 1\n", "b.py": "b = 1\n"})
    return tmp_path
