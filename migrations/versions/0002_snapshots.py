"""Repos, snapshots and the files in each snapshot.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"


def upgrade() -> None:
    op.create_table(
        "repos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("full_name", sa.String, nullable=False, unique=True),
        sa.Column("default_branch", sa.String, nullable=False),
        sa.Column("active_snapshot_id", sa.Integer),
    )
    op.create_table(
        "snapshots",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("repo_id", sa.Integer, sa.ForeignKey("repos.id"), nullable=False),
        sa.Column("commit_sha", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        sa.UniqueConstraint("repo_id", "commit_sha"),
    )
    # Added afterwards because repos and snapshots refer to each other.
    op.create_foreign_key(
        "fk_repos_active_snapshot",
        "repos",
        "snapshots",
        ["active_snapshot_id"],
        ["id"],
    )
    op.create_table(
        "snapshot_files",
        sa.Column(
            "snapshot_id",
            sa.Integer,
            sa.ForeignKey("snapshots.id"),
            primary_key=True,
        ),
        sa.Column("path", sa.String, primary_key=True),
        sa.Column("blob_sha", sa.String, nullable=False),
    )
    op.create_index("ix_snapshot_files_blob_sha", "snapshot_files", ["blob_sha"])


def downgrade() -> None:
    op.drop_table("snapshot_files")
    op.drop_constraint("fk_repos_active_snapshot", "repos", type_="foreignkey")
    op.drop_table("snapshots")
    op.drop_table("repos")
