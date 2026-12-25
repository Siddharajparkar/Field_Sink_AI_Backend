"""The retention job: old finished data goes, everything else stays."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from app.db.session import make_engine
from app.jobs.handlers import retention
from tests.integration.test_database import init_roles
from tests.support import run_alembic

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=UTC)
OLD = NOW - timedelta(days=120)
RECENT = NOW - timedelta(days=10)


class Blobs:
    def __init__(self, *paths):
        self.files = set(paths)

    def delete(self, path):
        self.files.discard(path)


@pytest.fixture
def engine(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    eng = make_engine(scratch_db)
    with eng.begin() as c:
        for sql in [
            "INSERT INTO svc.product_models VALUES ('m1','Chiller X','chiller')",
            "INSERT INTO svc.customers VALUES ('c1','Acme')",
            "INSERT INTO svc.sites VALUES ('s1','c1','Pune',18.52,73.85)",
            "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','SN1')",
            "INSERT INTO svc.depots VALUES ('d1','Pune',18.5,73.8)",
            "INSERT INTO svc.engineers (engineer_id, depot_id, name) VALUES ('e1','d1','Near')",
            "INSERT INTO app.roles VALUES ('customer','c')",
            "INSERT INTO app.users (user_id, role, name) VALUES ('u-c1','customer','Ann')",
        ]:
            c.execute(text(sql))
    yield eng
    eng.dispose()


def ticket(c, tid, status, at):
    c.execute(text("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status, created_at) "
                   "VALUES (:t, 'c1', 'a1', :s, :at)"), {"t": tid, "s": status, "at": at})
    c.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) VALUES (:e, :t, 'ticket.created', '{}', :at)"),
              {"e": f"ev-{tid}", "t": tid, "at": at})
    c.execute(text("INSERT INTO svc.work_orders (wo_id, ticket_id, engineer_id, status) VALUES (:w, :t, 'e1', 'closed')"),
              {"w": f"wo-{tid}", "t": tid})
    c.execute(text("INSERT INTO app.offers (offer_id, wo_id, engineer_id, status) VALUES (:o, :w, 'e1', 'accepted')"),
              {"o": f"of-{tid}", "w": f"wo-{tid}"})
    c.execute(text("INSERT INTO app.uploads (upload_id, ticket_id, kind, status, blob_path) VALUES (:u, :t, 'photo', 'stored', :p)"),
              {"u": f"up-{tid}", "t": tid, "p": f"photos/{tid}.jpg"})
    c.execute(text("INSERT INTO app.chat_threads (thread_id, user_id, ticket_id, created_at) VALUES (:h, 'u-c1', :t, :at)"),
              {"h": f"th-{tid}", "t": tid, "at": at})
    c.execute(text("INSERT INTO app.chat_messages (message_id, thread_id, role, text, created_at) VALUES (:m, :h, 'user', 'hi', :at)"),
              {"m": f"m-{tid}", "h": f"th-{tid}", "at": at})


def count(engine, table, where="TRUE"):
    with engine.connect() as c:
        return c.execute(text(f"SELECT count(*) FROM {table} WHERE {where}")).scalar_one()


def test_old_finished_tickets_go_with_everything_about_them_and_nothing_else_does(engine):
    with engine.begin() as c:
        ticket(c, "t-old", "closed", OLD)
        ticket(c, "t-cancelled", "cancelled", OLD)
        ticket(c, "t-open-old", "in_progress", OLD)  # still being worked on: never deleted, however old
        ticket(c, "t-recent", "closed", RECENT)
        c.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) VALUES ('ev-late', 't-cancelled', 'note', '{}', :at)"),
                  {"at": RECENT})  # something happened lately: it stays for now
        c.execute(text("INSERT INTO app.notifications (notification_id, user_id, kind, text, created_at) VALUES ('n-old','u-c1','ticket_done','x',:a),('n-new','u-c1','ticket_done','y',:b)"),
                  {"a": OLD, "b": RECENT})
        c.execute(text("INSERT INTO app.chat_threads (thread_id, user_id, created_at) VALUES ('th-loose','u-c1',:a)"), {"a": OLD})
        c.execute(text("INSERT INTO app.chat_messages (message_id, thread_id, role, text, created_at) VALUES ('m-loose','th-loose','user','hello',:a)"), {"a": OLD})
        c.execute(text("INSERT INTO app.agent_runs (run_id, ticket_id, graph, status, started_at) VALUES ('r-old','t-open-old','triage','ok',:a),('r-new','t-open-old','triage','ok',:b)"),
                  {"a": OLD, "b": RECENT})
    blobs = Blobs("photos/t-old.jpg", "photos/t-open-old.jpg", "photos/t-recent.jpg", "photos/t-cancelled.jpg")

    removed = retention.run(engine, blobs, 3, NOW)

    assert count(engine, "svc.tickets", "ticket_id = 't-old'") == 0
    assert count(engine, "svc.work_orders", "wo_id = 'wo-t-old'") == 0
    assert count(engine, "app.offers", "offer_id = 'of-t-old'") == 0
    assert count(engine, "app.uploads", "upload_id = 'up-t-old'") == 0
    assert count(engine, "app.chat_threads", "thread_id = 'th-t-old'") == 0
    assert count(engine, "svc.ticket_events", "event_id = 'ev-t-old'") == 0
    assert count(engine, "app.chat_messages", "thread_id = 'th-t-old'") == 0
    assert blobs.files == {"photos/t-open-old.jpg", "photos/t-recent.jpg", "photos/t-cancelled.jpg"}  # the file goes with the row
    # open, recent and recently active tickets stay with all their records
    assert count(engine, "svc.tickets") == 3 and count(engine, "svc.work_orders") == 3 and count(engine, "app.uploads") == 3
    assert count(engine, "app.notifications", "notification_id = 'n-old'") == 0 and count(engine, "app.notifications", "notification_id = 'n-new'") == 1
    assert count(engine, "app.chat_threads", "thread_id = 'th-loose'") == 0 and count(engine, "app.chat_messages", "thread_id = 'th-loose'") == 0
    assert count(engine, "app.agent_runs", "run_id = 'r-old'") == 0 and count(engine, "app.agent_runs", "run_id = 'r-new'") == 1
    # the change log keeps no copy of what was deleted
    assert count(engine, "app.audit_log", "entity IN ('t-old', 'wo-t-old')") == 0
    assert count(engine, "app.audit_log", "entity = 't-recent'") > 0
    assert count(engine, "app.users") == 1  # people are never deleted
    assert removed["svc.tickets"] == 1 and removed["blobs"] == 1


def test_a_second_run_finds_nothing_more(engine):
    with engine.begin() as c:
        ticket(c, "t-old", "closed", OLD)
    retention.run(engine, Blobs("photos/t-old.jpg"), 3, NOW)
    assert retention.run(engine, Blobs(), 3, NOW) == {}


def test_the_cutoff_is_calendar_months():
    assert retention.cutoff(3, datetime(2026, 12, 25, tzinfo=UTC)) == datetime(2026, 9, 25, tzinfo=UTC)
    assert retention.cutoff(3, datetime(2026, 5, 31, tzinfo=UTC)) == datetime(2026, 2, 28, tzinfo=UTC)
    assert retention.cutoff(12, datetime(2026, 1, 15, tzinfo=UTC)) == datetime(2025, 1, 15, tzinfo=UTC)
