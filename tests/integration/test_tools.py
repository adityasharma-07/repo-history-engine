from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from history_engine.agent.tools import READ_LINES, ToolError, Tools
from history_engine.ingestion.history import embed_history, store_pulls
from tests.integration.helpers import NAME, commit, run_git
from tests.integration.test_history import pull
from tests.integration.test_search import WordEmbedder, index


@pytest.fixture
def tools(session: Session, work: Path) -> Tools:
    (work / "docs").mkdir()
    commit(
        work,
        {
            "one.py": "def alpha():\n    return 1\n",
            "docs/two.py": "def alpha_too():\n    return 2\n",
            "long.py": "x = 0\n" * (READ_LINES + 50),
        },
    )
    index(session, work)
    pulls = [
        pull(1, "2024-05-01T00:00:00Z", "alpha first", "one.py"),
        pull(2, "2024-07-01T00:00:00Z", "alpha second", "one.py"),
        pull(3, "2024-06-01T00:00:00Z", "unrelated", "docs/two.py"),
    ]
    store_pulls(session, NAME, [pulls])
    embed_history(session, NAME, WordEmbedder())
    return Tools(session, NAME, work / ".git", WordEmbedder())


def test_code_search_can_be_limited_to_a_folder(tools: Tools) -> None:
    [only] = tools.search_code("alpha", path_prefix="docs/")
    assert only.id == "code:docs/two.py:1-2"
    assert only.url.endswith(f"/blob/{tools.commit_sha}/docs/two.py#L1-L2")


def test_history_search_puts_similar_pull_requests_first(tools: Tools) -> None:
    found = [source.id for source in tools.search_history("alpha")]
    assert found == ["pr:1", "pr:2", "pr:3"]


def test_reading_a_range_and_a_long_file(tools: Tools) -> None:
    assert tools.read_file("one.py", 2, 2).text == "    return 1"
    assert tools.read_file("long.py").id == f"code:long.py:1-{READ_LINES}"


@pytest.mark.parametrize("path", ["missing.py", "../one.py", "/etc/passwd", "link.py"])
def test_only_recorded_files_can_be_read(tools: Tools, path: str) -> None:
    with pytest.raises(ToolError):
        tools.read_file(path)


def test_bad_requests_are_reported(tools: Tools) -> None:
    with pytest.raises(ToolError):
        tools.read_file("one.py", 50)
    with pytest.raises(ToolError):
        tools.read_file("one.py", 2, 1)
    with pytest.raises(ToolError):
        tools.get_history_item(999)


def test_file_history_is_newest_first(tools: Tools) -> None:
    assert [source.id for source in tools.file_history("one.py")] == ["pr:2", "pr:1"]
    assert tools.get_history_item(1).url == "https://example.test/pull/1"


def test_lines_are_traced_to_the_merged_pull_request(
    session: Session, work: Path
) -> None:
    commit(work, {"one.py": "a = 1\nb = 1\n"})
    run_git(work, "checkout", "-b", "feature")
    commit(work, {"one.py": "a = 1\nb = 2\n"})
    run_git(work, "checkout", "main")
    run_git(work, "merge", "--no-ff", "-m", "Merge pull request #5 from x/y", "feature")
    commit(work, {"one.py": "a = 1\nb = 2\nc = 3\n"})
    index(session, work)
    store_pulls(session, NAME, [[pull(5, "2024-05-01T00:00:00Z", "set b", "one.py")]])
    tools = Tools(session, NAME, work / ".git", WordEmbedder())

    [merged] = tools.line_history("one.py", 2, 2)
    assert merged.id == "pr:5"
    assert "set b" in merged.text
    assert "2: b = 2" in merged.text

    [direct] = tools.line_history("one.py", 3, 3)
    assert direct.id.startswith("commit:")

    with pytest.raises(ToolError):
        tools.line_history("../one.py", 1, 1)
