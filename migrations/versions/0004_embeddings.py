"""Embeddings.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision: str = "0004"
down_revision: str | None = "0003"


def upgrade() -> None:
    op.create_table(
        "embeddings",
        sa.Column("owner_type", sa.String, primary_key=True),
        sa.Column("owner_id", sa.Integer, primary_key=True),
        sa.Column("model", sa.String, primary_key=True),
        sa.Column("vector", Vector(768), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("embeddings")
