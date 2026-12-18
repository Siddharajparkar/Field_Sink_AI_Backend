"""Gives a job what it needs to be finished: an after photo and the checked asset code."""
from sqlalchemy import text

from app.core.deps import get_engine
from app.db.rls import RlsContext, rls_transaction
from app.modules.tickets import service as tk


def give_proof(wo_id: str, engine=None) -> None:
    engine = engine or get_engine()
    with rls_transaction(engine, RlsContext.system()) as conn:
        ticket = conn.execute(text("SELECT ticket_id FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).scalar_one()
        conn.execute(text("INSERT INTO app.uploads (upload_id, ticket_id, kind, status, blob_path) "
                          "VALUES (:u, :t, 'after', 'stored', :u)"), {"u": f"proof-{wo_id}", "t": ticket})
    tk.add_event(engine, ticket, "asset.verified", {"wo_id": wo_id})
