"""Cut a Python file into chunks along function and class boundaries.

Every non-blank line lands in a chunk. A function or method, with its decorators
and nested functions, is one chunk. What is left over (imports, constants, class
headers and attributes) forms "module" and "class" chunks.
"""

from collections.abc import Iterator
from dataclasses import dataclass

import tree_sitter_python
from tree_sitter import Language, Node, Parser

# Bump when the output changes, so old and new chunks are never mixed.
CHUNKER_VERSION = 1
MAX_LINES = 100
OVERLAP_LINES = 10

_PYTHON = Language(tree_sitter_python.language())


@dataclass(frozen=True)
class Chunk:
    symbol: str | None  # "Class.method", or None for module code
    kind: str  # "function", "class", "module" or "lines"
    start_line: int  # 1-based, inclusive
    end_line: int
    content: str


@dataclass(frozen=True)
class _Span:
    symbol: str | None
    kind: str
    start: int  # 0-based, inclusive
    end: int


def chunk_source(source: str) -> list[Chunk]:
    lines = source.split("\n")
    if lines[-1] == "":
        lines.pop()
    if not lines:
        return []

    root = Parser(_PYTHON).parse(source.encode()).root_node
    if root.has_error:
        # Boundaries cannot be trusted, so fall back to fixed windows.
        spans = [_Span(None, "lines", 0, len(lines) - 1)]
    else:
        spans = list(_scope(root, lines, 0, len(lines) - 1, None))

    chunks: list[Chunk] = []
    for span in sorted(spans, key=lambda s: s.start):
        chunks.extend(_to_chunks(span, lines))
    return chunks


def _scope(
    body: Node, lines: list[str], first: int, last: int, class_name: str | None
) -> Iterator[_Span]:
    """Spans for the lines first..last, which hold a module or a class."""
    covered = first  # first line not yet given to a span
    gap_kind = "class" if class_name else "module"

    for node in body.named_children:
        definition = node
        if node.type == "decorated_definition":
            definition = node.child_by_field_name("definition") or node
        if definition.type not in ("function_definition", "class_definition"):
            continue
        name_node = definition.child_by_field_name("name")
        if name_node is None or name_node.text is None:
            continue
        name = name_node.text.decode()
        symbol = f"{class_name}.{name}" if class_name else name

        start = node.start_point.row
        # Comments directly above a definition belong to it.
        while start > covered and lines[start - 1].lstrip().startswith("#"):
            start -= 1
        end = node.end_point.row
        if start < covered:  # shares a line with the previous definition
            continue
        if start > covered:
            yield _Span(class_name, gap_kind, covered, start - 1)

        block = definition.child_by_field_name("body")
        if definition.type == "class_definition" and block is not None:
            yield from _scope(block, lines, start, end, symbol)
        else:
            yield _Span(symbol, "function", start, end)
        covered = end + 1

    if covered <= last:
        yield _Span(class_name, gap_kind, covered, last)


def _to_chunks(span: _Span, lines: list[str]) -> Iterator[Chunk]:
    """Trim blank edges, then split anything longer than MAX_LINES."""
    start, end = span.start, span.end
    while start <= end and not lines[start].strip():
        start += 1
    while end >= start and not lines[end].strip():
        end -= 1

    while start <= end:
        stop = min(start + MAX_LINES - 1, end)
        content = "\n".join(line.rstrip("\r") for line in lines[start : stop + 1])
        yield Chunk(span.symbol, span.kind, start + 1, stop + 1, content)
        if stop == end:
            return
        start = stop + 1 - OVERLAP_LINES
