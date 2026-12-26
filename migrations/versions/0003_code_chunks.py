"""Chunks of code, keyed by blob.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"


def upgrade() -> None:
    op.create_table(
        "code_chunks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("blob_sha", sa.String, nullable=False),
        sa.Column("chunker_version", sa.Integer, nullable=False),
        sa.Column("symbol", sa.String),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("start_line", sa.Integer, nullable=False),
        sa.Column("end_line", sa.Integer, nullable=False),
        sa.Column("content", sa.String, nullable=False),
        sa.UniqueConstraint("blob_sha", "chunker_version", "start_line"),
    )


def downgrade() -> None:
    op.drop_table("code_chunks")
