import json
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from history_engine.agent.loop import answer_once
from history_engine.agent.tools import Tools
from history_engine.evaluation import why
from tests.integration.helpers import NAME, commit
from tests.integration.test_loop import ScriptedModel
from tests.integration.test_search import WordEmbedder, index


@pytest.fixture
def tools(session: Session, work: Path) -> Tools:
    commit(work, {"one.py": "def alpha():\n    return 1\n"})
    index(session, work)
    return Tools(session, NAME, work / ".git", WordEmbedder())


def test_one_search_then_an_answer_with_no_tools(tools: Tools) -> None:
    model = ScriptedModel("One [code:one.py:1-2].")
    result = answer_once("alpha?", tools, model)
    assert [source.id for source in result.cited] == ["code:one.py:1-2"]
    assert len(model.seen) == 1 and model.seen[0][1] == []


def test_a_run_is_graded_blind_and_totalled(
    tools: Tools, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    questions = [
        {"id": 1, "question": "why?", "answerable": True, "reference": "r", "source": ""},
        {"id": 2, "question": "who?", "answerable": False},
    ]
    monkeypatch.setattr(why, "QUESTIONS", tmp_path / "q.json")
    why.QUESTIONS.write_text(json.dumps(questions))
    model = ScriptedModel("I couldn't find evidence for this.")
    results = why.run(questions, tools, model, directory=tmp_path)
    sheet = why.write_sheet(results, tmp_path / "sheet.md")
    text = sheet.read_text()
    assert "loop" not in text and "single" not in text

    with pytest.raises(SystemExit, match="0 of 8 grades"):
        why.score(results, text)
    with pytest.raises(SystemExit, match="write yes"):
        why.score(results, text.replace("correct: ", "correct: maybe"))
    filled = text.replace("correct: ", "correct: yes").replace(
        "supported: ", "supported: no"
    )
    lines = why.score(results, filled)
    assert "loop, correct: yes 1, partly 0, no 0 (of 1)" in lines
    assert "single search, declined: yes 1, partly 0, no 0 (of 1)" in lines
    with pytest.raises(SystemExit, match="exists"):
        why.write_sheet(results, sheet)
