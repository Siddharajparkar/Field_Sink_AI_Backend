"""Chat threads and messages (app.chat_threads, app.chat_messages). Postgres when DATABASE_URL is set, memory otherwise.

Every call takes the caller. In Postgres row-level security limits the rows to the caller's own threads (migration
0004); the memory store applies the same rule itself.
"""
import threading
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction

LANGUAGE = "en"  # English only for now (the language mirroring task 312 is dropped)


def _when(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _thread(row) -> dict:
    return {"thread_id": row["thread_id"], "ticket_id": row["ticket_id"], "language": row["language"] or LANGUAGE,
            "created_at": _when(row["created_at"])}


def _message(row) -> dict:
    return {"message_id": row["message_id"], "thread_id": row["thread_id"], "role": row["role"], "text": row["text"],
            "text_en": row["text_en"], "created_at": _when(row["created_at"])}


def _new_message(thread_id: str, role: str, body: str, at: datetime) -> dict:
    return {"message_id": f"msg-{uuid4().hex}", "thread_id": thread_id, "role": role, "text": body, "text_en": body,
            "created_at": at}


class MemoryChatRepository:
    def __init__(self):
        self._threads: dict[str, dict] = {}
        self._messages: list[dict] = []
        self._lock = threading.Lock()

    def _mine(self, ctx: RlsContext, thread_id: str) -> dict | None:
        row = self._threads.get(thread_id)
        return row if row and row["user_id"] == ctx.user_id else None

    def create(self, ctx: RlsContext, at: datetime) -> dict:
        row = {"thread_id": f"th-{uuid4().hex}", "user_id": ctx.user_id, "ticket_id": None, "language": LANGUAGE,
               "created_at": at}
        with self._lock:
            self._threads[row["thread_id"]] = row
        return _thread(row)

    def get(self, ctx: RlsContext, thread_id: str) -> dict | None:
        row = self._mine(ctx, thread_id)
        return _thread(row) if row else None

    def latest(self, ctx: RlsContext) -> dict | None:
        """The thread the caller used last."""
        with self._lock:
            mine = {t["thread_id"]: t["created_at"] for t in self._threads.values() if t["user_id"] == ctx.user_id}
            for m in self._messages:
                if m["thread_id"] in mine:
                    mine[m["thread_id"]] = max(mine[m["thread_id"]], m["created_at"])
        return self.get(ctx, max(mine, key=mine.get)) if mine else None

    def add(self, ctx: RlsContext, thread_id: str, role: str, body: str, at: datetime) -> dict:
        row = _new_message(thread_id, role, body, at)
        with self._lock:
            self._messages.append(row)
        return _message(row)

    def messages(self, ctx: RlsContext, thread_id: str) -> list[dict]:
        if not self._mine(ctx, thread_id):
            return []
        with self._lock:
            return [_message(m) for m in self._messages if m["thread_id"] == thread_id]

    def set_ticket(self, ctx: RlsContext, thread_id: str, ticket_id: str) -> None:
        if row := self._mine(ctx, thread_id):
            row["ticket_id"] = ticket_id


class PgChatRepository:
    THREAD = "SELECT thread_id, ticket_id, language, created_at FROM app.chat_threads t "

    def __init__(self, engine: Engine):
        self.engine = engine

    def _one(self, ctx: RlsContext, sql: str, **params):
        with rls_transaction(self.engine, ctx) as conn:
            row = conn.execute(text(sql), {"u": ctx.user_id, **params}).mappings().first()
        return _thread(row) if row else None

    def create(self, ctx, at):
        return self._one(ctx, "INSERT INTO app.chat_threads (thread_id, user_id, language, created_at) "
                              "VALUES (:t, :u, :l, :at) RETURNING thread_id, ticket_id, language, created_at",
                         t=f"th-{uuid4().hex}", l=LANGUAGE, at=at)

    def get(self, ctx, thread_id):
        return self._one(ctx, self.THREAD + "WHERE thread_id = :t AND user_id = :u", t=thread_id)

    def latest(self, ctx):
        return self._one(ctx, self.THREAD + "WHERE user_id = :u ORDER BY greatest(created_at, (SELECT max(m.created_at) "
                         "FROM app.chat_messages m WHERE m.thread_id = t.thread_id)) DESC LIMIT 1")

    def add(self, ctx, thread_id, role, body, at):
        row = _new_message(thread_id, role, body, at)
        with rls_transaction(self.engine, ctx) as conn:
            conn.execute(text("INSERT INTO app.chat_messages (message_id, thread_id, role, text, text_en, created_at) "
                              "VALUES (:message_id, :thread_id, :role, :text, :text_en, :created_at)"), row)
        return _message(row)

    def messages(self, ctx, thread_id):
        with rls_transaction(self.engine, ctx) as conn:
            rows = conn.execute(text(
                "SELECT m.* FROM app.chat_messages m JOIN app.chat_threads t ON t.thread_id = m.thread_id "
                "WHERE m.thread_id = :t AND t.user_id = :u ORDER BY m.created_at"),
                {"t": thread_id, "u": ctx.user_id}).mappings()
            return [_message(r) for r in rows]

    def set_ticket(self, ctx, thread_id, ticket_id):
        with rls_transaction(self.engine, ctx) as conn:
            conn.execute(text("UPDATE app.chat_threads SET ticket_id = :k WHERE thread_id = :t AND user_id = :u"),
                         {"k": ticket_id, "t": thread_id, "u": ctx.user_id})
