"""Runs against the real database from compose.yaml, after migrations."""

from sqlalchemy import create_engine, text

from history_engine.config import Settings


def test_pgvector_cosine_distance() -> None:
    engine = create_engine(Settings().database_url)
    with engine.connect() as connection:
        same, right_angle = connection.execute(
            text(
                "SELECT CAST('[1,0]' AS vector) <=> CAST('[2,0]' AS vector), "
                "CAST('[1,0]' AS vector) <=> CAST('[0,1]' AS vector)"
            )
        ).one()
    engine.dispose()
    # Cosine distance compares direction only, so length makes no difference.
    assert same == 0
    assert right_angle == 1
