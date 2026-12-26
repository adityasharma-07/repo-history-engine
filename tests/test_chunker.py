from history_engine.ingestion.chunker import (
    MAX_LINES,
    OVERLAP_LINES,
    Chunk,
    chunk_source,
)

SAMPLE = """\
import os

LIMIT = 3


# Retries are capped.
@retry(times=LIMIT)
async def fetch(url):
    def parse(data):
        return data

    return parse(url)


class Client(Base):
    \"\"\"Talks to the server.\"\"\"

    timeout = 5

    @property
    def name(self):
        return "client"

    retries = 2

    class Config:
        def load(self):
            pass
"""


def summary(chunks: list[Chunk]) -> list[tuple[str | None, str, int, int]]:
    return [(c.symbol, c.kind, c.start_line, c.end_line) for c in chunks]


def test_sample_boundaries() -> None:
    assert summary(chunk_source(SAMPLE)) == [
        (None, "module", 1, 3),
        ("fetch", "function", 6, 12),  # comment, decorator, async, nested def
        ("Client", "class", 15, 18),
        ("Client.name", "function", 20, 22),
        ("Client", "class", 24, 24),  # attribute between methods
        ("Client.Config", "class", 26, 26),
        ("Client.Config.load", "function", 27, 28),
    ]


def test_content_matches_line_numbers() -> None:
    lines = SAMPLE.split("\n")
    for chunk in chunk_source(SAMPLE):
        assert chunk.content == "\n".join(lines[chunk.start_line - 1 : chunk.end_line])


def test_every_non_blank_line_is_in_a_chunk() -> None:
    covered = {
        number
        for c in chunk_source(SAMPLE)
        for number in range(c.start_line, c.end_line + 1)
    }
    for number, line in enumerate(SAMPLE.split("\n"), start=1):
        assert not line.strip() or number in covered


def test_syntax_error_falls_back_to_line_windows() -> None:
    assert summary(chunk_source("def broken(:\n    pass\n")) == [(None, "lines", 1, 2)]


def test_long_function_is_split_with_overlap() -> None:
    source = "def long():\n" + "    x = 1\n" * 150
    first, second = chunk_source(source)
    assert (first.start_line, first.end_line) == (1, MAX_LINES)
    assert (second.start_line, second.end_line) == (MAX_LINES - OVERLAP_LINES + 1, 151)
    assert first.symbol == second.symbol == "long"


def test_empty_and_blank_files_have_no_chunks() -> None:
    assert chunk_source("") == []
    assert chunk_source("\n\n") == []
