"""Full-text search over chunks.

Revision ID: 0005
Revises: 0004
"""

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"

# Punctuation and underscores become spaces, so Postgres cannot read "self.app.run"
# as a host name. camelCase names are indexed both whole and in parts. The 'simple'
# configuration does no stemming, which would mangle identifiers.
WORDS = (
    r"regexp_replace(coalesce(symbol, '') || ' ' || content, '[^A-Za-z0-9]+', ' ', 'g')"
)
PARTS = (
    rf"regexp_replace(regexp_replace({WORDS}, '([a-z0-9])([A-Z])', '\1 \2', 'g'),"
    r" '([A-Z])([A-Z][a-z])', '\1 \2', 'g')"
)


def upgrade() -> None:
    op.execute(
        "ALTER TABLE code_chunks ADD COLUMN search_vector tsvector GENERATED ALWAYS AS "
        f"(to_tsvector('simple', {WORDS} || ' ' || {PARTS})) STORED"
    )
    op.execute(
        "CREATE INDEX ix_code_chunks_search_vector "
        "ON code_chunks USING gin (search_vector)"
    )


def downgrade() -> None:
    op.drop_column("code_chunks", "search_vector")
