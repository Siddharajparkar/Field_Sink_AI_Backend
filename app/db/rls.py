"""Row-level security context: tell Postgres who is asking, then query (decision D-019).

    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        conn.execute(text("SELECT * FROM svc.tickets"))     # only the rows this person may see

The settings are transaction-local (set_config(..., true)), so they can never leak to the next request on a
pooled connection. With no context the policies show nothing. Policies: migration 0004.
"""
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy import Connection, Engine, text


@dataclass(frozen=True)
class RlsContext:
    role: str
    user_id: str | None = None
    customer_id: str | None = None
    engineer_id: str | None = None

    @classmethod
    def from_claims(cls, claims) -> "RlsContext":
        return cls(role=claims.role, user_id=claims.sub, customer_id=claims.customer_id,
                   engineer_id=claims.engineer_id)

    @classmethod
    def system(cls) -> "RlsContext":
        """For the backend's own jobs and agents (they act for the system, not for a person)."""
        return cls(role="system")


def apply_context(conn: Connection, ctx: RlsContext) -> None:
    for key in ("role", "user_id", "customer_id", "engineer_id"):
        conn.execute(text("SELECT set_config(:name, :value, true)"),
                     {"name": f"app.{key}", "value": getattr(ctx, key) or ""})


@contextmanager
def rls_transaction(engine: Engine, ctx: RlsContext) -> Iterator[Connection]:
    with engine.begin() as conn:
        apply_context(conn, ctx)
        yield conn
