"""Azure adapter for the service_system port: the system of record is the FieldServe schema (svc) in the PostgreSQL
database, which on Azure is Azure Database for PostgreSQL (the server in DATABASE_URL).

Select it with ADAPTERS__SERVICE_SYSTEM=azure. It needs no key of its own: it reads and writes the same database as
the app (tickets, assets, work orders), so a ticket created here is a real ticket that triage and dispatch pick up
(a new ticket starts in the first state of spec/states.yaml, `new`). The open-ticket limit and the priority are the
business of the tickets module, which a foundation adapter does not import: raise tickets through the API when those
rules matter. To use another system of record (for example a field-service product), add a file next to this one with
the same four methods and select it the same way.
"""
from sqlalchemy import Engine, text

from app.core.ids import sortable_id
from app.db.rls import RlsContext, rls_transaction

IS_FAKE = False
INITIAL_STATUS = "new"


def _plain(row) -> dict:
    return {k: (v.isoformat().replace("+00:00", "Z") if hasattr(v, "isoformat") else v) for k, v in row._mapping.items()}


class AzureServiceSystem:
    def __init__(self, engine: Engine):
        self.engine = engine

    def _one(self, sql: str, params: dict) -> dict | None:
        with rls_transaction(self.engine, RlsContext.system()) as conn:
            row = conn.execute(text(sql), params).first()
        return _plain(row) if row else None

    def get_ticket(self, ticket_id: str) -> dict | None:
        return self._one("SELECT * FROM svc.tickets WHERE ticket_id = :t", {"t": ticket_id})

    def get_asset(self, asset_id: str) -> dict | None:
        return self._one(
            "SELECT a.asset_id, a.site_id, a.model_id, a.serial_no, m.name AS model_name, s.customer_id "
            "FROM svc.assets a LEFT JOIN svc.product_models m ON m.model_id = a.model_id "
            "LEFT JOIN svc.sites s ON s.site_id = a.site_id WHERE a.asset_id = :a", {"a": asset_id})

    def get_work_order(self, wo_id: str) -> dict | None:
        return self._one("SELECT * FROM svc.work_orders WHERE wo_id = :w", {"w": wo_id})

    def create_ticket(self, customer_id: str, asset_id: str, summary: str) -> dict:
        tid = sortable_id("t")
        with rls_transaction(self.engine, RlsContext.system()) as conn:
            conn.execute(text("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status, summary) "
                              "VALUES (:t, :c, :a, :s, :sum)"),
                         {"t": tid, "c": customer_id, "a": asset_id, "s": INITIAL_STATUS, "sum": summary})
        return self.get_ticket(tid) or {}


def create() -> AzureServiceSystem:
    from app.core.deps import get_engine

    engine = get_engine()
    if engine is None:
        raise RuntimeError("The Azure service system needs DATABASE_URL (Azure Database for PostgreSQL).")
    return AzureServiceSystem(engine)
