"""Who may upload to, or look at photos of, a ticket.

Rule (same for upload and view):
  lead, admin  -> any ticket that exists
  customer     -> tickets of their own customer (app.users.contact_id -> svc.customer_contacts.customer_id)
  engineer     -> tickets with a work order assigned to them (app.users.engineer_id -> svc.work_orders)
  anyone else  -> no

The route's contract roles (x-roles in C1) are checked first; this is the per-ticket check after it.

Where the data comes from: Postgres when DATABASE_URL is set, the C7 fixtures otherwise (dev and contract
tests), the same split app/core/deps.py uses. The tickets module (M3) has no service function for this yet,
so the read-only lookups live here. When M3 adds one (for example tickets.service.can_view_ticket), call that
instead and delete this file.
"""
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy import Engine, text

from app.core.fixtures import load
from app.db.rls import RlsContext, rls_transaction
from app.modules.customer.repository import fixture_tickets

SEE_ALL_ROLES = frozenset({"lead", "admin"})


@dataclass(frozen=True)
class Viewer:
    user_id: str
    role: str


class TicketDirectory(Protocol):
    def ticket_customer(self, ticket_id: str) -> str | None:
        """customer_id of the ticket, or None when the ticket does not exist."""

    def customer_of_user(self, user_id: str) -> str | None: ...

    def engineer_of_user(self, user_id: str) -> str | None: ...

    def engineer_on_ticket(self, engineer_id: str, ticket_id: str) -> bool: ...


class FixtureTicketDirectory:
    """Reads fixtures/*.json (C7). Used when there is no database."""

    def ticket_customer(self, ticket_id):
        return next((t["customer_id"] for t in fixture_tickets() if t["ticket_id"] == ticket_id), None)

    def _user(self, user_id):
        return next((u for u in load("users") if u["user_id"] == user_id), {})

    def customer_of_user(self, user_id):
        contact_id = self._user(user_id).get("contact_id")
        return next((c["customer_id"] for c in load("contacts") if c["contact_id"] == contact_id), None)

    def engineer_of_user(self, user_id):
        return self._user(user_id).get("engineer_id")

    def engineer_on_ticket(self, engineer_id, ticket_id):
        return any(w["ticket_id"] == ticket_id and w.get("engineer_id") == engineer_id for w in load("work_orders"))


class PgTicketDirectory:
    """Read-only lookups in svc.tickets, svc.work_orders, svc.customer_contacts and app.users.

    They run as the system: with no caller set, row-level security hides every ticket from the app login. What a
    person may do with the answer is decided by can_access_ticket below, so always call that before using a ticket.
    """

    def __init__(self, engine: Engine):
        self.engine = engine

    def _one(self, sql: str, **params):
        with rls_transaction(self.engine, RlsContext.system()) as conn:
            return conn.execute(text(sql), params).scalar()

    def ticket_customer(self, ticket_id):
        return self._one("SELECT customer_id FROM svc.tickets WHERE ticket_id = :t", t=ticket_id)

    def customer_of_user(self, user_id):
        return self._one("SELECT cc.customer_id FROM app.users u JOIN svc.customer_contacts cc "
                         "ON cc.contact_id = u.contact_id WHERE u.user_id = :u AND u.active", u=user_id)

    def engineer_of_user(self, user_id):
        return self._one("SELECT engineer_id FROM app.users WHERE user_id = :u AND active", u=user_id)

    def engineer_on_ticket(self, engineer_id, ticket_id):
        return bool(self._one("SELECT EXISTS (SELECT 1 FROM svc.work_orders WHERE ticket_id = :t "
                              "AND engineer_id = :e)", t=ticket_id, e=engineer_id))


def ticket_exists(directory: TicketDirectory, ticket_id: str) -> bool:
    return directory.ticket_customer(ticket_id) is not None


def can_access_ticket(directory: TicketDirectory, viewer: Viewer, ticket_id: str) -> bool:
    """True when the viewer may upload to or view photos of this (existing) ticket."""
    if viewer.role in SEE_ALL_ROLES:
        return True
    if viewer.role == "customer":
        mine = directory.customer_of_user(viewer.user_id)
        return mine is not None and mine == directory.ticket_customer(ticket_id)
    if viewer.role == "engineer":
        engineer_id = directory.engineer_of_user(viewer.user_id)
        return engineer_id is not None and directory.engineer_on_ticket(engineer_id, ticket_id)
    return False