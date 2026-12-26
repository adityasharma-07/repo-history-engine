"""Database tables. Migrations in migrations/versions must match these."""

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# A vector column has a fixed size. A model with another size needs its own column.
EMBEDDING_DIM = 768


class Base(DeclarativeBase):
    pass


class Repo(Base):
    __tablename__ = "repos"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(unique=True)
    default_branch: Mapped[str]
    active_snapshot_id: Mapped[int | None] = mapped_column(
        ForeignKey("snapshots.id", use_alter=True, name="fk_repos_active_snapshot")
    )


class Snapshot(Base):
    __tablename__ = "snapshots"
    __table_args__ = (UniqueConstraint("repo_id", "commit_sha"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    repo_id: Mapped[int] = mapped_column(ForeignKey("repos.id"))
    commit_sha: Mapped[str]
    status: Mapped[str]


class SnapshotFile(Base):
    __tablename__ = "snapshot_files"

    snapshot_id: Mapped[int] = mapped_column(ForeignKey("snapshots.id"), primary_key=True)
    path: Mapped[str] = mapped_column(primary_key=True)
    blob_sha: Mapped[str] = mapped_column(index=True)


class CodeChunk(Base):
    """Keyed by file contents, not path, so identical files are chunked once."""

    __tablename__ = "code_chunks"
    __table_args__ = (UniqueConstraint("blob_sha", "chunker_version", "start_line"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    blob_sha: Mapped[str]
    chunker_version: Mapped[int]
    symbol: Mapped[str | None]
    kind: Mapped[str]
    start_line: Mapped[int]
    end_line: Mapped[int]
    content: Mapped[str]


class Embedding(Base):
    """Kept apart from chunks so that models can be compared."""

    __tablename__ = "embeddings"

    owner_type: Mapped[str] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(primary_key=True)
    model: Mapped[str] = mapped_column(primary_key=True)
    vector: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))
