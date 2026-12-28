"""Read-only lookups a model can make while answering a question about a repo."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from history_engine.db import HistoryFile, HistoryItem, Repo, Snapshot, SnapshotFile
from history_engine.embedding import Embedder
from history_engine.ingestion import git
from history_engine.ingestion.history import OWNER_TYPE
from history_engine.retrieval.files import Setup, rank_files
from history_engine.retrieval.search import Mode, find_snapshot, search_code

# Results are kept short so that several fit in a model's context.
RESULTS = 8
SNIPPET_CHARS = 1200
ITEM_CHARS = 8000
READ_LINES = 200
FILE_HISTORY_ITEMS = 20
SUGGESTED_FILES = 10
LINE_HISTORY_ITEMS = 8

# How a merge commit or a squashed one names its pull request.
PULL_NUMBER = re.compile(r"^Merge pull request #(\d+)|\(#(\d+)\)$")

SIMILAR_SQL = text(
    """
    SELECT h.external_id
    FROM history_items h
    JOIN repos r ON r.id = h.repo_id
    JOIN embeddings e
      ON e.owner_type = :owner_type AND e.owner_id = h.id AND e.model = :model
    WHERE r.full_name = :full_name
    ORDER BY e.vector <=> CAST(:query AS vector), h.external_id
    LIMIT :limit
    """
)


class ToolError(Exception):
    """A request that cannot be served. The message is meant for the model."""


@dataclass(frozen=True)
class Source:
    """Something an answer can cite."""

    id: str
    url: str
    text: str


class Tools:
    def __init__(
        self, session: Session, full_name: str, clone: Path, embedder: Embedder
    ) -> None:
        self.session = session
        self.full_name = full_name
        self.clone = clone
        self.embedder = embedder
        self.snapshot_id = find_snapshot(session, full_name, None)
        self.commit_sha = session.scalars(
            select(Snapshot.commit_sha).where(Snapshot.id == self.snapshot_id)
        ).one()

    def suggest_files(self, issue: str) -> list[Source]:
        """The files most likely to need changing, from code and history."""
        paths = rank_files(
            self.session,
            self.full_name,
            issue,
            self.embedder,
            Setup.COMBINED,
            before=datetime.now(UTC),
        )
        return [
            Source(f"file:{path}", self._file_url(path), "")
            for path in paths[:SUGGESTED_FILES]
        ]

    def search_code(self, query: str, path_prefix: str = "") -> list[Source]:
        hits = search_code(
            self.session,
            self.full_name,
            query,
            self.embedder,
            RESULTS,
            mode=Mode.HYBRID,
            path_prefix=path_prefix,
        )
        return [
            self._code(hit.path, hit.start_line, hit.end_line, hit.content)
            for hit in hits
        ]

    def search_history(self, query: str) -> list[Source]:
        [vector] = self.embedder.embed([query])
        numbers = self.session.scalars(
            SIMILAR_SQL,
            {
                "query": "[" + ",".join(map(str, vector)) + "]",
                "full_name": self.full_name,
                "owner_type": OWNER_TYPE,
                "model": self.embedder.model,
                "limit": RESULTS,
            },
        )
        return [self._pull(self._item(number), SNIPPET_CHARS) for number in numbers]

    def read_file(self, path: str, start_line: int = 1, end_line: int = 0) -> Source:
        """end_line 0 means as far as one read allows."""
        lines, start, last = self._lines(path, start_line, end_line)
        return self._code(path, start, last, "\n".join(lines[start - 1 : last]), None)

    def line_history(self, path: str, start_line: int, end_line: int) -> list[Source]:
        """The changes that last touched these lines, biggest share first."""
        code, start, last = self._lines(path, start_line, end_line)
        changes = git.blame(self.clone, self.commit_sha, path, start, last)
        # The most lines first, so a one-line tidy-up does not push out the rest.
        changes.sort(key=lambda change: -len(change.lines))
        shown = changes[:LINE_HISTORY_ITEMS]
        return [self._change(path, code, change) for change in shown]

    def _change(self, path: str, code: list[str], change: git.Blame) -> Source:
        # With numbers alone, a model mixes up which change touched which line.
        quoted = "\n".join(f"{n}: {code[n - 1].strip()}" for n in change.lines[:10])
        note = f"Last changed these lines of {path}:\n{quoted}"
        named = PULL_NUMBER.search(change.subject)
        item = self._find(int(named[1] or named[2])) if named else None
        if item is not None:
            pull = self._pull(item, SNIPPET_CHARS)
            return Source(pull.id, pull.url, f"{note}\n{pull.text}")
        url = f"https://github.com/{self.full_name}/commit/{change.commit_sha}"
        text = f"{note}\n{change.subject}"
        return Source(f"commit:{change.commit_sha[:10]}", url, text)

    def _lines(
        self, path: str, start_line: int, end_line: int
    ) -> tuple[list[str], int, int]:
        """The file's lines, and the requested range clipped to them."""
        # Only paths recorded for the snapshot can be read.
        blob_sha = self.session.scalar(
            select(SnapshotFile.blob_sha).where(
                SnapshotFile.snapshot_id == self.snapshot_id, SnapshotFile.path == path
            )
        )
        if blob_sha is None:
            raise ToolError(f"there is no file {path}")
        content = git.read_blobs(self.clone, [blob_sha])[blob_sha]
        lines = content.decode(errors="replace").splitlines()
        start = max(start_line, 1)
        if start > len(lines):
            raise ToolError(f"{path} has {len(lines)} lines")
        last = min(end_line or len(lines), len(lines), start + READ_LINES - 1)
        if last < start:
            raise ToolError("end_line is before start_line")
        return lines, start, last

    def get_history_item(self, number: int) -> Source:
        return self._pull(self._item(number), ITEM_CHARS)

    def file_history(self, path: str) -> list[Source]:
        """The merged pull requests that changed a path, newest first."""
        items = self.session.scalars(
            select(HistoryItem)
            .join(Repo, Repo.id == HistoryItem.repo_id)
            .join(HistoryFile, HistoryFile.history_item_id == HistoryItem.id)
            .where(Repo.full_name == self.full_name, HistoryFile.path == path)
            .order_by(HistoryItem.merged_at.desc())
            .limit(FILE_HISTORY_ITEMS)
        )
        return [self._pull(item, 0) for item in items]

    def _item(self, number: int) -> HistoryItem:
        item = self._find(number)
        if item is None:
            raise ToolError(f"there is no merged pull request {number}")
        return item

    def _find(self, number: int) -> HistoryItem | None:
        return self.session.scalar(
            select(HistoryItem)
            .join(Repo, Repo.id == HistoryItem.repo_id)
            .where(Repo.full_name == self.full_name, HistoryItem.external_id == number)
        )

    def _file_url(self, path: str) -> str:
        return f"https://github.com/{self.full_name}/blob/{self.commit_sha}/{quote(path)}"

    def _code(
        self,
        path: str,
        start: int,
        end: int,
        content: str,
        limit: int | None = SNIPPET_CHARS,
    ) -> Source:
        url = f"{self._file_url(path)}#L{start}-L{end}"
        return Source(f"code:{path}:{start}-{end}", url, content[:limit])

    def _pull(self, item: HistoryItem, body_chars: int) -> Source:
        heading = f"{item.title} (merged {item.merged_at:%Y-%m-%d})"
        body = item.body[:body_chars]
        content = f"{heading}\n\n{body}" if body else heading
        return Source(f"pr:{item.external_id}", item.url, content)
