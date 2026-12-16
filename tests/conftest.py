"""A throwaway Postgres 16 (pgserver, runs from the user folder, no install, no Docker).

Set TEST_DATABASE_URL to use your own scratch database instead.
Every test works in its own scratch database, created and dropped here.
"""
import os
import uuid

import psycopg
import pytest
from psycopg import sql
from sqlalchemy.engine import make_url


@pytest.fixture(scope="session")
def admin_url(tmp_path_factory):
    env_url = os.environ.get("TEST_DATABASE_URL")
    if env_url:
        yield env_url
        return
    try:
        import pgserver
    except ModuleNotFoundError as exc:
        if exc.name != "pgserver":
            raise
        pytest.skip(
            "pgserver provides bundled PostgreSQL only for Python 3.11/3.12; "
            "set TEST_DATABASE_URL to run database tests on this Python"
        )

    server = pgserver.get_server(tmp_path_factory.mktemp("pg"), cleanup_mode="stop")
    yield server.get_uri()
    server.cleanup()


@pytest.fixture
def scratch_db(admin_url):
    """A fresh empty database. Returns its URL (admin login)."""
    name = f"scratch_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    url = make_url(admin_url).set(database=name).render_as_string(hide_password=False)  # works with ?host=/socket/dir too
    yield url
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
