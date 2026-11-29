"""Alembic environment. One linear chain. The URL comes from DATABASE_URL (never stored)."""
import os

from alembic import context
from sqlalchemy import create_engine, pool

config = context.config


def get_url() -> str:
    url = config.get_main_option("sqlalchemy.url") or os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("Set the DATABASE_URL environment variable (see .env.example).")
    # Use the psycopg 3 driver.
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def run_migrations_online() -> None:
    engine = create_engine(get_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        # Keep the version table in schema app: schema public may not be writable for app roles.
        context.configure(connection=connection, target_metadata=None, version_table_schema="app")
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError("Offline mode is not supported. Run against a database.")
run_migrations_online()
