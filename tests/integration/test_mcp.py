import asyncio
from contextlib import nullcontext
from pathlib import Path

import pytest
from mcp import Client
from mcp.types import CallToolResult, TextContent
from sqlalchemy.orm import Session

from history_engine.ingestion.history import embed_history, store_pulls
from history_engine.mcp_server import create_server
from tests.integration.helpers import NAME, commit
from tests.integration.test_history import pull
from tests.integration.test_search import WordEmbedder, index


@pytest.fixture
def server(session: Session, work: Path):
    commit(work, {"one.py": "def alpha():\n    return 1\n"})
    index(session, work)
    pulls = [pull(1, "2024-05-01T00:00:00Z", "alpha first", "one.py")]
    store_pulls(session, NAME, [pulls])
    embed_history(session, NAME, WordEmbedder())
    return create_server(NAME, work / ".git", lambda: nullcontext(session), WordEmbedder)


def call(server, name: str, arguments: dict[str, object]) -> CallToolResult:
    async def run() -> CallToolResult:
        async with Client(server, raise_exceptions=True) as client:
            return await client.call_tool(name, arguments)

    return asyncio.run(run())


def text_of(result: CallToolResult) -> str:
    [content] = result.content
    assert isinstance(content, TextContent)
    return content.text


def test_every_tool_is_listed_as_read_only(server) -> None:
    async def listed():
        async with Client(server) as client:
            return (await client.list_tools()).tools

    tools = asyncio.run(listed())
    assert sorted(tool.name for tool in tools) == [
        "file_history",
        "get_history_item",
        "line_history",
        "read_file",
        "search_code",
        "search_history",
        "suggest_files",
    ]
    assert all(tool.annotations.read_only_hint for tool in tools)


def test_results_carry_ids_and_links(server) -> None:
    found = text_of(call(server, "suggest_files", {"issue": "alpha is wrong"}))
    assert found.startswith("file:one.py\nhttps://github.com/")
    history = text_of(call(server, "search_history", {"query": "alpha"}))
    assert history.startswith("pr:1\nhttps://example.test/pull/1")


def test_a_bad_request_is_an_error_the_model_can_read(server) -> None:
    result = call(server, "read_file", {"path": "../secret"})
    assert result.is_error
    assert "there is no file ../secret" in text_of(result)
