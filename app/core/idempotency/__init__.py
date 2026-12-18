"""Repeat-request keys in app.idempotency_keys, so a retried write is not done twice, also after a restart.

The same key with the same request gets the stored answer; with another request it is refused. Only successful
answers are kept: after a failure the same key may be tried again. Sign-in calls and file uploads are not covered
(tokens are never stored, and a retried upload has a different boundary).
"""
import hashlib
import json

from sqlalchemy import Engine, text
from starlette.concurrency import run_in_threadpool

STALE_SECONDS = 120  # a reservation this old was left by a process that died
MAX_STORED = 256 * 1024


class KeyReused(ValueError):
    """The key was used before with a different request, or the first one is still running."""


def digest(*parts: bytes | str) -> str:
    h = hashlib.sha256()
    for part in parts:
        h.update(part.encode() if isinstance(part, str) else part)
        h.update(b"\x00")
    return h.hexdigest()


def reserve(engine: Engine, key: str, request_hash: str) -> tuple[int, dict] | None:
    """None: the caller now owns the key and must finish() or release() it. Else the stored (status, response)."""
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM app.idempotency_keys WHERE key = :k AND status_code IS NULL "
                          "AND created_at < now() - make_interval(secs => :s)"), {"k": key, "s": STALE_SECONDS})
        if conn.execute(text("INSERT INTO app.idempotency_keys (key, request_hash) VALUES (:k, :h) "
                             "ON CONFLICT (key) DO NOTHING RETURNING key"), {"k": key, "h": request_hash}).first():
            return None
        row = conn.execute(text("SELECT request_hash, status_code, response FROM app.idempotency_keys "
                                "WHERE key = :k"), {"k": key}).first()
    if row is None or row.status_code is None:
        raise KeyReused("The first request with this Idempotency-Key is still running")
    if row.request_hash != request_hash:
        raise KeyReused("Idempotency-Key was already used with a different request")
    return row.status_code, row.response


def finish(engine: Engine, key: str, status: int, response: dict) -> None:
    with engine.begin() as conn:
        conn.execute(text("UPDATE app.idempotency_keys SET status_code = :s, response = CAST(:r AS jsonb) "
                          "WHERE key = :k"), {"k": key, "s": status, "r": json.dumps(response, default=str)})


def release(engine: Engine, key: str) -> None:
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM app.idempotency_keys WHERE key = :k AND status_code IS NULL"), {"k": key})


class IdempotencyMiddleware:
    def __init__(self, app, *, settings, prefix: str, engine_of):
        self.app, self.settings, self.prefix, self.engine_of = app, settings, prefix, engine_of

    def _caller(self, headers: dict) -> str | None:
        """Who is asking, so two people never share a key. None: not signed in, nothing is stored."""
        from app.core.security import read_token

        scheme, _, token = headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            return None
        try:
            return read_token(self.settings, token, "access").sub
        except Exception:  # noqa: BLE001 - a bad token is refused by the route itself
            return None

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH", "DELETE"):
            return await self.app(scope, receive, send)
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        path, given = scope["path"], headers.get("idempotency-key", "").strip()
        caller = self._caller(headers) if given else None
        if (not caller or not path.startswith(self.prefix) or path.startswith(f"{self.prefix}/auth/")
                or headers.get("content-type", "").startswith("multipart/")):
            return await self.app(scope, receive, send)

        body, more = b"", True
        while more:
            message = await receive()
            body += message.get("body", b"")
            more = message.get("more_body", False)
        engine = self.engine_of()
        key = "http:" + digest(caller, scope["method"], path, given)
        try:
            stored = await run_in_threadpool(reserve, engine, key, digest(scope.get("query_string", b""), body))
        except KeyReused as exc:
            problem = json.dumps({"title": "Conflict", "status": 409, "detail": str(exc)})
            return await _reply(send, 409, problem, "application/problem+json")
        if stored:
            status, saved = stored
            return await _reply(send, status, saved["body"], saved["type"])

        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        status, kind, answer, keep = 500, "", bytearray(), True

        async def capture(message):
            nonlocal status, kind, keep
            if message["type"] == "http.response.start":
                status = message["status"]
                kind = dict(message["headers"]).get(b"content-type", b"").decode("latin-1")
                keep = not kind.startswith("text/event-stream")
            elif keep and message["type"] == "http.response.body":
                answer.extend(message.get("body", b""))
                keep = len(answer) <= MAX_STORED
            await send(message)

        done = False
        try:
            await self.app(scope, replay, capture)
            if 200 <= status < 300 and keep:
                await run_in_threadpool(finish, engine, key, status,
                                        {"body": bytes(answer).decode("utf-8", "replace"), "type": kind})
                done = True
        finally:
            if not done:
                await run_in_threadpool(release, engine, key)


async def _reply(send, status: int, body: str, kind: str) -> None:
    data = body.encode("utf-8")
    headers = [(b"content-length", str(len(data)).encode())]
    if kind:
        headers.append((b"content-type", kind.encode("latin-1")))
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": data})
