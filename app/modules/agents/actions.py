"""Actions the Copilot proposes and the engineer confirms (task 187). Nothing happens until they confirm.

Stored in app.action_proposals. The Copilot never runs one itself.
"""
import json

from sqlalchemy import Engine, text

from app.core.ids import sortable_id
from app.db.rls import RlsContext, rls_transaction
from app.modules.tickets import service as tk

SYSTEM = RlsContext.system()
LABELS = {"start_visit": "Start the visit", "open_finish": "Finish the job"}
TOOL_FOR_STATUS = {"assigned": "start_visit", "scheduled": "start_visit", "in_progress": "open_finish"}


def _action(row) -> dict:
    args = row.args or {}
    return {"proposal_id": row.proposal_id, "tool": row.tool, "label": LABELS.get(row.tool, row.tool),
            "status": row.status, "wo_id": args.get("wo_id")}


def propose(engine: Engine, message_id: str, user_id: str, job: dict) -> list[dict]:
    """The next step of this job, offered under the answer."""
    tool = TOOL_FOR_STATUS.get(job.get("status") or "")
    if not tool:
        return []
    with rls_transaction(engine, SYSTEM) as conn:
        row = conn.execute(text(
            "INSERT INTO app.action_proposals (proposal_id, tool, args, status, created_by) "
            "VALUES (:p, :t, CAST(:a AS jsonb), 'proposed', :u) RETURNING *"),
            {"p": sortable_id("act"), "t": tool, "a": json.dumps({"wo_id": job["wo_id"], "message_id": message_id}),
             "u": user_id}).first()
    return [_action(row)]


def for_message(engine: Engine, message_id: str) -> list[dict]:
    with rls_transaction(engine, SYSTEM) as conn:
        rows = conn.execute(text("SELECT * FROM app.action_proposals WHERE args->>'message_id' = :m "
                                 "ORDER BY proposal_id"), {"m": message_id}).all()
    return [_action(r) for r in rows]


def confirm(engine: Engine, proposal_id: str, user_id: str, engineer_id: str) -> dict:
    with rls_transaction(engine, SYSTEM) as conn:
        row = conn.execute(text("SELECT * FROM app.action_proposals WHERE proposal_id = :p AND created_by = :u "
                                "FOR UPDATE"), {"p": proposal_id, "u": user_id}).first()
    if row is None:
        raise tk.NotFound(f"Action not found: {proposal_id}")
    if row.status != "proposed":
        raise tk.Conflict("This action was already confirmed")
    if row.tool == "start_visit":
        tk.start_job(engine, row.args["wo_id"], engineer_id)  # refuses another engineer's job or a wrong state
    with rls_transaction(engine, SYSTEM) as conn:
        done = conn.execute(text("UPDATE app.action_proposals SET status = 'confirmed' WHERE proposal_id = :p "
                                 "RETURNING *"), {"p": proposal_id}).first()
    return _action(done)
