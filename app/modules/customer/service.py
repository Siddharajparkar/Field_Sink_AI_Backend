"""customer module logic: what one signed-in customer may read (task 303). Other modules call these functions.

A missing id and somebody else's id look the same (None, so 404): nobody can find out which ids exist.
"""
from functools import lru_cache
from pathlib import Path

import yaml

from app.db.rls import RlsContext
from app.modules.customer.repository import TICKET_FIELDS, CustomerReader, FixtureReader, PgReader

STATES = Path(__file__).resolve().parents[3] / "spec" / "states.yaml"


@lru_cache
def closed_states() -> frozenset[str]:
    """The states a ticket never leaves, from contract C4."""
    return frozenset(yaml.safe_load(STATES.read_text(encoding="utf-8"))["terminal"])


class CustomerService:
    def __init__(self, reader: CustomerReader):
        self.reader = reader

    def assets(self, ctx: RlsContext) -> list[dict]:
        return self.reader.assets(ctx.customer_id) if ctx.customer_id else []

    def asset(self, ctx: RlsContext, asset_id: str) -> dict | None:
        return next((a for a in self.assets(ctx) if a["asset_id"] == asset_id), None)

    def contacts(self, ctx: RlsContext) -> list[dict]:
        return self.reader.contacts(ctx.customer_id) if ctx.customer_id else []

    def tickets(self, ctx: RlsContext) -> list[dict]:
        if not ctx.customer_id:
            return []
        return [{k: t[k] for k in TICKET_FIELDS if k in t} for t in self.reader.tickets(ctx)]

    def ticket(self, ctx: RlsContext, ticket_id: str) -> dict | None:
        return next((t for t in self.tickets(ctx) if t["ticket_id"] == ticket_id), None)

    def open_tickets(self, ctx: RlsContext) -> list[dict]:
        return [t for t in self.tickets(ctx) if t["status"] not in closed_states()]

    def fault_codes(self, model_id: str) -> list[dict]:
        return self.reader.fault_codes(model_id)

    def response_hours(self, asset_id: str) -> float | None:
        return self.reader.response_hours(asset_id)

    def job(self, wo_id: str) -> dict | None:
        """For the review request (task 304). Not customer-scoped: the caller checks who may act on it."""
        return self.reader.job(wo_id)


def may_review(job: dict, user_id: str, customer_id: str | None) -> bool:
    """The person who raised the ticket signs it off. A ticket without a creator: anyone on that account."""
    if customer_id != job["customer_id"]:
        return False
    return job["created_by_user_id"] in (None, user_id)


def get_customer_service() -> CustomerService:
    """FastAPI dependency. Tests replace it with app.dependency_overrides."""
    from app.core.deps import get_engine

    engine = get_engine()
    return CustomerService(PgReader(engine) if engine else FixtureReader())
