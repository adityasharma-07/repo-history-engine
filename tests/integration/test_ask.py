import json
from contextlib import nullcontext
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from history_engine.api import ask
from history_engine.api.app import app
from history_engine.api.deps import get_embedder, get_session, get_sessions
from history_engine.ingestion import git
from tests.integration.helpers import NAME, commit
from tests.integration.test_loop import ScriptedModel, read
from tests.integration.test_search import WordEmbedder, index


@pytest.fixture
def client(session: Session, work: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    commit(work, {"one.py": "def alpha():\n    return 1\n"})
    index(session, work)
    monkeypatch.setattr(git, "clone_path", lambda name: work / ".git")
    model = ScriptedModel([read(path="one.py")], "One [code:one.py:1-2].")
    app.dependency_overrides = {
        get_session: lambda: session,
        get_sessions: lambda: lambda: nullcontext(session),
        get_embedder: WordEmbedder,
        ask.get_model: lambda: model,
    }
    yield TestClient(app)
    app.dependency_overrides = {}


def events(client: TestClient, repo: str) -> list[dict[str, Any]]:
    response = client.post("/ask", json={"repo": repo, "question": "what?"})
    assert response.status_code == 200
    return [json.loads(line) for line in response.text.splitlines()]


def test_steps_arrive_before_the_answer(client: TestClient) -> None:
    step, final = events(client, NAME)
    assert (step["type"], step["tool"]) == ("step", "read_file")
    assert final["type"] == "answer"
    assert final["cited"][0]["id"] == "code:one.py:1-2"


def test_an_unknown_repo_is_an_error_event(client: TestClient) -> None:
    assert events(client, "nobody/nothing") == [
        {"type": "error", "message": "repository is not indexed"}
    ]
    assert not ask.busy.locked()


def test_only_one_question_at_a_time(client: TestClient) -> None:
    with ask.busy:
        response = client.post("/ask", json={"repo": NAME, "question": "what?"})
    assert response.status_code == 429


@pytest.mark.parametrize("repo", ["../etc", "a/b/c", "plain"])
def test_the_repo_name_is_checked(client: TestClient, repo: str) -> None:
    response = client.post("/ask", json={"repo": repo, "question": "what?"})
    assert response.status_code == 422


def test_indexed_repos_are_listed(client: TestClient) -> None:
    assert NAME in client.get("/repos").json()


def test_earlier_exchanges_reach_the_model(client: TestClient) -> None:
    body = {
        "repo": NAME,
        "question": "and why?",
        "history": [{"question": "what is one?", "answer": "A function."}],
    }
    assert client.post("/ask", json=body).status_code == 200
    model = app.dependency_overrides[ask.get_model]()
    roles = [m["content"] for m in model.seen[0][0][1:]]
    assert roles == ["what is one?", "A function.", "and why?"]
