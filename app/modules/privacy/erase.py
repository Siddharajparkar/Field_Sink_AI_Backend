"""Erasing one person's data, and clearing old personal records (tasks 656, 343).

`plan` work is done inside one transaction and rolled back unless confirmed, so the preview counts exactly what a
confirmed run does. Run by hand only (scripts/erase_person.py); nothing here is scheduled.

Kept: tickets and work orders themselves (the service history of the machine), with the person's details removed
from their text. A customer organisation is not a person and stays.
"""
import re
from collections import Counter

from sqlalchemy import Engine, text

from app.db.rls import RlsContext, apply_context

ERASED = "[erased]"
SKIP_TABLES = ("config_values", "config_history", "prompts", "policy_rules")


class NotFound(LookupError):
    pass


def _ids(rows, key):
    return [r[key] for r in rows]


def find_person(conn, who: str) -> tuple[list[dict], list[dict]]:
    """`who` is a user id, contact id, e-mail address or phone number: the sign-ins and contact records that match."""
    def rows(sql, **params):
        return [dict(r._mapping) for r in conn.execute(text(sql), params)]

    match = "lower(email) = lower(:w) OR phone = :w"
    users = rows(f"SELECT * FROM app.users WHERE user_id = :w OR {match}", w=who)
    contacts = rows(f"SELECT * FROM svc.customer_contacts WHERE contact_id = :w OR {match}", w=who)
    emails = [x["email"] for x in users + contacts if x["email"]]
    phones = [x["phone"] for x in users + contacts if x["phone"]]
    more = {"e": [e.lower() for e in emails], "p": phones}
    users = rows("SELECT * FROM app.users WHERE user_id = ANY(:u) OR lower(email) = ANY(:e) OR phone = ANY(:p)",
                 u=_ids(users, "user_id"), **more)
    contacts = rows("SELECT * FROM svc.customer_contacts WHERE contact_id = ANY(:c) OR lower(email) = ANY(:e) "
                    "OR phone = ANY(:p)",
                    c=_ids(contacts, "contact_id") + [u["contact_id"] for u in users if u["contact_id"]], **more)
    if not users and not contacts:
        raise NotFound(f"Nobody found for {who!r}")
    return users, contacts


def _count(done: Counter, what: str, result) -> None:
    if result.rowcount > 0:
        done[what] += result.rowcount


def _remove_uploads(conn, done: Counter, where: str, params: dict) -> tuple[list[str], list[str]]:
    """Returns the stored files to delete and the search entries made from those photos."""
    found = conn.execute(text(f"SELECT upload_id, ticket_id, blob_path FROM app.uploads WHERE {where}"), params).all()
    ids = [r.upload_id for r in found]
    cases = conn.execute(text("SELECT case_id FROM app.resolved_cases WHERE ticket_id = ANY(:t)"),
                         {"t": [r.ticket_id for r in found]}).scalars().all()
    conn.execute(text("DELETE FROM app.location_access_log WHERE upload_id = ANY(:i)"), {"i": ids})
    _count(done, "photos", conn.execute(text("DELETE FROM app.uploads WHERE upload_id = ANY(:i)"), {"i": ids}))
    return [r.blob_path for r in found if r.blob_path], [f"img-{c}" for c in cases]


def _scrub(conn, done: Counter, values: list[str]) -> None:
    """Replace the person's name, e-mail and phone in every text and JSON field of svc and app."""
    pattern = "|".join(re.escape(v) for v in sorted(set(values), key=len, reverse=True) if len(v) >= 4)
    if not pattern:
        return
    columns = conn.execute(text(
        "SELECT table_schema, table_name, column_name, data_type FROM information_schema.columns "
        "WHERE table_schema IN ('svc', 'app') AND data_type IN ('text', 'jsonb') "
        "ORDER BY table_name = 'audit_log', table_schema, table_name")).all()  # the log last: updates write to it
    for c in columns:
        if c.table_name in SKIP_TABLES:
            continue
        table, column = f'{c.table_schema}."{c.table_name}"', f'"{c.column_name}"'
        cast = "::jsonb" if c.data_type == "jsonb" else ""
        extra = ", inverse_op = NULL" if c.table_name == "audit_log" and c.column_name != "inverse_op" else ""  # an erased value cannot be put back
        _count(done, "text fields cleaned", conn.execute(text(
            f"UPDATE {table} SET {column} = regexp_replace({column}::text, :p, :r, 'gi'){cast}{extra} "
            f"WHERE {column}::text ~* :p"), {"p": pattern, "r": ERASED}))


def erase(engine: Engine, who: str, *, confirm: bool, blobs=None, ingest: Engine | None = None) -> dict:
    """What was (or, without `confirm`, would be) removed."""
    done: Counter = Counter()
    with engine.connect() as conn:
        transaction = conn.begin()
        apply_context(conn, RlsContext.system())
        users, contacts = find_person(conn, who)
        u = {"u": _ids(users, "user_id")}
        values = [x[k] for x in users + contacts for k in ("name", "email", "phone") if x[k]]
        files, documents = _remove_uploads(conn, done, "created_by = ANY(:u)", u)
        for what, sql in (
            ("chat messages", ("DELETE FROM app.chat_messages WHERE thread_id IN "
                              "(SELECT thread_id FROM app.chat_threads WHERE user_id = ANY(:u))")),
            ("chats", "DELETE FROM app.chat_threads WHERE user_id = ANY(:u)"),
            ("copilot messages", ("DELETE FROM app.copilot_messages WHERE session_id IN "
                                 "(SELECT session_id FROM app.copilot_sessions WHERE user_id = ANY(:u))")),
            ("copilot chats", "DELETE FROM app.copilot_sessions WHERE user_id = ANY(:u)"),
            ("notifications", "DELETE FROM app.notifications WHERE user_id = ANY(:u)"),
            ("sessions", "DELETE FROM app.refresh_tokens WHERE user_id = ANY(:u)"),
            ("consent records", "DELETE FROM app.consents WHERE user_id = ANY(:u)"),
            ("sign-ins closed", ("UPDATE app.users SET name = 'Erased person', email = NULL, phone = NULL, "
                                "password_hash = NULL, active = false WHERE user_id = ANY(:u)")),
        ):
            _count(done, what, conn.execute(text(sql), u))
        _count(done, "contacts anonymised", conn.execute(text(
            "UPDATE svc.customer_contacts SET name = 'Erased person', email = NULL, phone = NULL "
            "WHERE contact_id = ANY(:c)"), {"c": _ids(contacts, "contact_id")}))
        _count(done, "engineer records anonymised", conn.execute(text(
            "UPDATE svc.engineers SET name = 'Erased person', email = NULL, phone = NULL "
            "WHERE engineer_id = ANY(:e)"), {"e": [x["engineer_id"] for x in users if x["engineer_id"]]}))
        _scrub(conn, done, values)
        if confirm:
            transaction.commit()
        else:
            transaction.rollback()
    if documents:
        done["photo search entries"] = len(documents)
    if confirm:
        _remove_outside(files, documents, blobs, ingest)
    return dict(done)


def expire(engine: Engine, months: int, *, confirm: bool, blobs=None, ingest: Engine | None = None) -> dict:
    """Photos, chats and notifications older than the retention period."""
    done: Counter = Counter()
    old = {"m": months}
    before = "now() - make_interval(months => :m)"
    with engine.connect() as conn:
        transaction = conn.begin()
        apply_context(conn, RlsContext.system())
        files, documents = _remove_uploads(conn, done, f"created_at < {before}", old)
        for prefix, label in (("chat", "chat"), ("copilot", "copilot chat")):
            owner, key = ("chat_threads", "thread_id") if prefix == "chat" else ("copilot_sessions", "session_id")
            _count(done, f"{label} messages", conn.execute(text(
                f"DELETE FROM app.{prefix}_messages WHERE created_at < {before}"), old))
            _count(done, f"{label}s", conn.execute(text(
                f"DELETE FROM app.{owner} o WHERE o.created_at < {before} AND NOT EXISTS "
                f"(SELECT 1 FROM app.{prefix}_messages m WHERE m.{key} = o.{key})"), old))
        _count(done, "notifications", conn.execute(text(
            f"DELETE FROM app.notifications WHERE created_at < {before}"), old))
        if confirm:
            transaction.commit()
        else:
            transaction.rollback()
    if confirm:
        _remove_outside(files, documents, blobs, ingest)
    return dict(done)


def _remove_outside(files: list[str], documents: list[str], blobs, ingest: Engine | None) -> None:
    """Stored photo files and knowledge entries. After the database commit, so a failure can be run again."""
    if documents:
        if ingest is None:
            raise RuntimeError("DATABASE_URL_INGEST is needed to remove photo entries from search")
        with ingest.begin() as conn:
            conn.execute(text("DELETE FROM kb.chunks WHERE doc_id = ANY(:d)"), {"d": documents})
            conn.execute(text("DELETE FROM kb.documents WHERE doc_id = ANY(:d)"), {"d": documents})
    for path in files:
        blobs.delete(path)
