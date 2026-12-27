"""Pull request history.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"


def upgrade() -> None:
    op.create_table(
        "history_items",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("repo_id", sa.Integer, sa.ForeignKey("repos.id"), nullable=False),
        sa.Column("type", sa.String, nullable=False),
        sa.Column("external_id", sa.Integer, nullable=False),
        sa.Column("title", sa.String, nullable=False),
        sa.Column("body", sa.String, nullable=False),
        sa.Column("url", sa.String, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("merged_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("repo_id", "type", "external_id"),
    )
    op.create_table(
        "history_files",
        sa.Column(
            "history_item_id",
            sa.Integer,
            sa.ForeignKey("history_items.id"),
            primary_key=True,
        ),
        sa.Column("path", sa.String, primary_key=True),
    )


def downgrade() -> None:
    op.drop_table("history_files")
    op.drop_table("history_items")
