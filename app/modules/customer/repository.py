"""Read-only lookups for one customer (task 303): their assets, contacts and tickets.

Postgres when DATABASE_URL is set, the C7 fixtures otherwise (the split app/core/deps.py uses). Every lookup takes the
customer from the signed-in caller, never from the request, so another customer's id simply finds nothing.
"""
from typing import Protocol

from sqlalchemy import Engine, text

from app.core.fixtures import load
from app.db.rls import RlsContext, rls_transaction
from app.modules.core import catalogue
from app.providers import registry

TICKET_FIELDS = ("ticket_id", "customer_id", "asset_id", "fault_id", "status", "priority", "summary", "created_at")


class CustomerReader(Protocol):
    def assets(self, customer_id: str) -> list[dict]: ...

    def contacts(self, customer_id: str) -> list[dict]: ...

    def tickets(self, ctx: RlsContext) -> list[dict]:
        """The caller's own account's tickets, newest first."""

    def fault_codes(self, model_id: str) -> list[dict]: ...

    def response_hours(self, asset_id: str) -> float | None: ...

    def job(self, wo_id: str) -> dict | None:
        """{work_order, ticket_id, customer_id, created_by_user_id} of a work order."""


def fixture_tickets() -> list[dict]:
    """The fixture tickets, plus those created since the start (the Fake service system keeps them in memory)."""
    created = getattr(registry.get_adapter("service_system"), "tickets", None)
    return [dict(t) for t in created.values()] if isinstance(created, dict) else load("tickets")


class FixtureReader:
    def assets(self, customer_id):
        names = {m["model_id"]: m["name"] for m in load("product_models")}
        sites = {s["site_id"] for c in load("customers") if c["customer_id"] == customer_id for s in c["sites"]}
        return [{**a, "model_name": names.get(a["model_id"], a["model_id"])}
                for a in load("assets") if a["site_id"] in sites]

    def contacts(self, customer_id):
        return [c for c in load("contacts") if c["customer_id"] == customer_id]

    def tickets(self, ctx):
        mine = [t for t in fixture_tickets() if t["customer_id"] == ctx.customer_id]
        return sorted(mine, key=lambda t: t["created_at"], reverse=True)

    def fault_codes(self, model_id):
        return [f for f in load("fault_codes") if f["model_id"] == model_id]

    def response_hours(self, asset_id):
        return None  # the fixtures have no contracts

    def job(self, wo_id):
        wo = next((w for w in load("work_orders") if w["wo_id"] == wo_id), None)
        ticket = wo and next((t for t in fixture_tickets() if t["ticket_id"] == wo["ticket_id"]), None)
        if not ticket:
            return None
        return {"work_order": wo, "ticket_id": ticket["ticket_id"], "customer_id": ticket["customer_id"],
                "created_by_user_id": ticket.get("created_by_user_id")}


def _json(row) -> dict:
    """Dates and numbers as the API shows them; empty columns are left out."""
    out = {}
    for key, value in row.items():
        if value is None:
            continue
        if hasattr(value, "isoformat"):
            value = value.isoformat().replace("+00:00", "Z")
        elif hasattr(value, "as_tuple"):  # Decimal
            value = float(value)
        out[key] = value
    return out


class PgReader:
    def __init__(self, engine: Engine):
        self.engine = engine

    def _all(self, sql: str, **params) -> list[dict]:
        with self.engine.connect() as conn:
            return [_json(r) for r in conn.execute(text(sql), params).mappings()]

    def assets(self, customer_id):
        return self._all("SELECT a.asset_id, a.site_id, a.model_id, a.serial_no, a.qr_code, a.install_date, "
                         "m.name AS model_name FROM svc.assets a JOIN svc.sites s ON s.site_id = a.site_id "
                         "JOIN svc.product_models m ON m.model_id = a.model_id "
                         "WHERE s.customer_id = :c ORDER BY a.asset_id", c=customer_id)

    def contacts(self, customer_id):
        rows = self._all("SELECT contact_id, customer_id, name, email, phone, is_signoff FROM svc.customer_contacts "
                         "WHERE customer_id = :c ORDER BY contact_id", c=customer_id)
        return [{"name": "", "email": "", "phone": "", **r} for r in rows]  # the contract requires these keys

    def tickets(self, ctx):
        # Row-level security limits the rows as well; the WHERE keeps the rule visible (and true for an admin login).
        with rls_transaction(self.engine, ctx) as conn:
            rows = conn.execute(text(f"SELECT {', '.join(TICKET_FIELDS)} FROM svc.tickets WHERE customer_id = :c "
                                     "ORDER BY created_at DESC, ticket_id DESC"), {"c": ctx.customer_id}).mappings()
            return [{"priority": "", **_json(r)} for r in rows]

    def fault_codes(self, model_id):
        return catalogue.fault_codes(self.engine, model_id)

    def response_hours(self, asset_id):
        with self.engine.connect() as conn:
            hours = conn.execute(text("SELECT min(response_hours) FROM svc.contracts WHERE asset_id = :a"),
                                 {"a": asset_id}).scalar()
        return float(hours) if hours is not None else None

    def job(self, wo_id):
        with rls_transaction(self.engine, RlsContext.system()) as conn:
            row = conn.execute(text(
                "SELECT w.wo_id, w.ticket_id, w.engineer_id, w.status, w.est_cost, w.est_hours, w.scheduled_at, "
                "t.customer_id, t.created_by_user_id FROM svc.work_orders w "
                "JOIN svc.tickets t ON t.ticket_id = w.ticket_id WHERE w.wo_id = :w"), {"w": wo_id}).mappings().first()
        if row is None:
            return None
        wo = _json(row)
        return {"customer_id": wo.pop("customer_id"), "created_by_user_id": wo.pop("created_by_user_id", None),
                "ticket_id": wo["ticket_id"], "work_order": wo}
