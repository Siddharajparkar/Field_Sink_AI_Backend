"""A throwaway Postgres 16 (pgserver, runs from the user folder, no install, no Docker).

Set TEST_DATABASE_URL to use your own scratch database instead.

Every test works in its own scratch database, created and dropped here.

"""

import atexit
import os
import uuid

import psycopg
import pytest
from psycopg import sql
from sqlalchemy.engine import make_url

os.environ.setdefault("ALLOW_FIXTURES", "true")  # run-time code never answers from fixtures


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

    server = pgserver.get_server(
        tmp_path_factory.mktemp("pg"),
        cleanup_mode="stop",
    )

    try:
        yield server.get_uri()

    finally:
        # pgserver registers this callback automatically.

        # Unregister it before explicit cleanup to prevent a

        # second cleanup after pytest closes its logging streams.

        atexit.unregister(server._cleanup)

        server.cleanup()


@pytest.fixture
def scratch_db(admin_url):
    """A fresh empty database. Returns its URL (admin login)."""

    name = f"scratch_{uuid.uuid4().hex[:10]}"

    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    url = make_url(admin_url).set(database=name).render_as_string(hide_password=False)  # works with ?host=/socket/dir too
    try:
        yield url
    finally:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))


@pytest.fixture(autouse=True)
def _no_open_ticket_limits(request, monkeypatch):
    """Most tests raise several tickets on one machine; the open-ticket limits (B4) apply only where a test asks for
    the fixture `real_open_limits`."""
    if "real_open_limits" not in request.fixturenames:
        from app.modules.tickets import service

        monkeypatch.setattr(service, "open_limits", lambda: (1000, 1000))


@pytest.fixture
def real_open_limits():
    return None


@pytest.fixture(autouse=True)
def _ranked_first_offer(request, monkeypatch):
    """The tests written before first-come offers check the model-chosen offer (assignment.first_offer = ranked); a test
    that checks first-come offers asks for the fixture `fcfs_offers`."""
    if "fcfs_offers" not in request.fixturenames:
        from app.modules.tickets import service

        monkeypatch.setattr(service, "first_offer_mode", lambda: "ranked")


@pytest.fixture
def fcfs_offers():
    return None
