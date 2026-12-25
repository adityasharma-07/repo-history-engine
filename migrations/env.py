"""Alembic entry point. Takes the database URL from Settings, not alembic.ini."""

from alembic import context
from sqlalchemy import create_engine

from history_engine.config import Settings

engine = create_engine(Settings().database_url)
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
