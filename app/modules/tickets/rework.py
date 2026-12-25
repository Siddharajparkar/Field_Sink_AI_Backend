"""Reopened tickets (rework). A customer who says "not fixed" opens the next round of the same ticket: a new work order
linked to the one they answered, a brief of what happened before, a new estimate and a new offer.

This file holds only what is read from and written to the database for it: the round rows, and what the earlier rounds
left behind (who went, what they wrote, which parts, what the customer said). Nothing here is decided by a model.
"""
import json

from sqlalchemy import Connection, text

from app.core.ids import sortable_id
from app.core.redaction import redact_contact


def open_next(conn: Connection, wo, ticket_id: str, stars: int | None, said: str | None, max_rounds: int) -> dict | None:
    """Record the reopening and close the answered work order as reworked. None when the ticket was reopened as often as
    `rework.max_rounds` allows: it then goes to the lead."""
    current = int(getattr(wo, "round", None) or 1)
    conn.execute(text("UPDATE svc.work_orders SET status = 'reworked' WHERE wo_id = :w"), {"w": wo.wo_id})
    conn.execute(text("UPDATE app.offers SET status = 'expired', ended_at = now() WHERE wo_id = :w AND status = 'pending'"),
                 {"w": wo.wo_id})
    if current - 1 >= max_rounds:
        return None
    rework_id = sortable_id("rw")
    conn.execute(text("INSERT INTO app.rework_rounds (rework_id, ticket_id, round, from_wo_id, stars, customer_text) "
                      "VALUES (:r, :t, :n, :w, :s, :x)"),
                 {"r": rework_id, "t": ticket_id, "n": current + 1, "w": wo.wo_id, "s": stars, "x": said})
    return {"rework_id": rework_id, "round": current + 1}


def visit_of(conn: Connection, wo_id: str) -> dict:
    """What one visit left behind: who went, when, the engineer's notes and the confirmed log."""
    row = conn.execute(text(
        "SELECT w.wo_id, w.round, w.engineer_id, e.name AS engineer_name, v.started_at, v.finished_at, "
        "l.raw_notes, l.structured FROM svc.work_orders w LEFT JOIN svc.engineers e ON e.engineer_id = w.engineer_id "
        "LEFT JOIN app.visits v ON v.wo_id = w.wo_id LEFT JOIN app.visit_logs l ON l.visit_id = v.visit_id "
        "WHERE w.wo_id = :w ORDER BY v.started_at NULLS LAST LIMIT 1"), {"w": wo_id}).first()
    if row is None:
        return {}
    log = row.structured or {}
    return {"wo_id": row.wo_id, "round": int(row.round or 1), "engineer_id": row.engineer_id,
            "engineer_name": row.engineer_name,
            "started_at": row.started_at.isoformat() if row.started_at else None,
            "finished_at": row.finished_at.isoformat() if row.finished_at else None,
            "notes": row.raw_notes, "summary": log.get("summary"), "root_cause": log.get("root_cause"),
            "fix_steps": log.get("fix_steps") or [], "parts_used": log.get("parts_used") or [],
            "hours": log.get("hours")}


def _row(conn: Connection, where: str, value: str):
    return conn.execute(text(f"SELECT * FROM app.rework_rounds WHERE {where} = :v ORDER BY round DESC LIMIT 1"),
                        {"v": value}).first()


def for_work_order(conn: Connection, wo_id: str) -> dict | None:
    """The rework part of a work order that is a later round: the customer's words, what the previous visit did, the
    brief, and the rounds before that. None for a first visit."""
    row = _row(conn, "to_wo_id", wo_id)
    return None if row is None else context_of(conn, row)


def pending_for_ticket(conn: Connection, ticket_id: str) -> dict | None:
    """The reopening whose new work order is not made yet (triage of the next round is still to run)."""
    row = conn.execute(text("SELECT * FROM app.rework_rounds WHERE ticket_id = :t AND to_wo_id IS NULL "
                            "ORDER BY round DESC LIMIT 1"), {"t": ticket_id}).first()
    return None if row is None else dict(row._mapping)


def context_of(conn: Connection, row) -> dict:
    """The earlier rounds as seen from one reopening: the customer's words, the visit they answered, the rounds before."""
    previous = visit_of(conn, row.from_wo_id)
    earlier = []
    cursor = row.from_wo_id
    while cursor:  # walk back through the rounds before the previous one
        link = _row(conn, "to_wo_id", cursor)
        if link is None:
            break
        earlier.append({"round": link.round - 1, "customer_said": link.customer_text, **visit_of(conn, link.from_wo_id)})
        cursor = link.from_wo_id
    photos = [{"caption": p.caption, "error_codes": list(p.error_codes or []), "text": p.ocr_text}
              for p in conn.execute(text(  # what the earlier photos of this ticket show (read once, when they came in)
                  "SELECT caption, error_codes, ocr_text FROM app.upload_analysis WHERE ticket_id = :t "
                  "AND status = 'read' AND confirmed IS DISTINCT FROM false ORDER BY created_at"), {"t": row.ticket_id})]
    return {"round": row.round, "customer_said": row.customer_text, "stars": row.stars, "brief": row.brief,
            "previous": previous, "earlier_rounds": earlier[::-1], "photos": photos}


def context_for_ticket(conn: Connection, ticket_id: str) -> dict | None:
    """The same as for_work_order, for the newest round of a ticket (the new work order may not exist yet)."""
    row = conn.execute(text("SELECT * FROM app.rework_rounds WHERE ticket_id = :t ORDER BY round DESC LIMIT 1"),
                       {"t": ticket_id}).first()
    return None if row is None else context_of(conn, row)


def link(conn: Connection, rework_id: str, to_wo_id: str, brief: dict) -> None:
    conn.execute(text("UPDATE app.rework_rounds SET to_wo_id = :w, brief = CAST(:b AS jsonb), status = 'triaged' "
                      "WHERE rework_id = :r"), {"w": to_wo_id, "b": json.dumps(brief), "r": rework_id})


def as_text(context: dict | None, chars: int) -> str:
    """The earlier rounds as plain text for a model, without contact details, cut to `chars`."""
    if not context:
        return ""
    said = context.get("customer_said") or "no details given"
    lines = [f"This is round {context['round']} of this ticket. The customer said the earlier fix did not work: {said}"]
    for visit in [*context.get("earlier_rounds", []), context.get("previous") or {}]:
        if not visit:
            continue
        parts = ", ".join(str(p.get("name") or p.get("part_no") or p) if isinstance(p, dict) else str(p)
                          for p in visit.get("parts_used") or [])
        lines.append(f"Round {visit.get('round', '?')}: engineer {visit.get('engineer_name') or visit.get('engineer_id')}. "
                     f"Summary: {visit.get('summary') or visit.get('notes') or 'none written'}. "
                     f"Root cause: {visit.get('root_cause') or 'not recorded'}. Parts used: {parts or 'none'}.")
    for photo in context.get("photos") or []:
        seen = " ".join(p for p in (photo.get("caption"), "Error code " + ", ".join(photo["error_codes"]) if photo.get("error_codes") else "") if p)
        if seen:
            lines.append(f"Earlier photo shows: {seen}.")
    brief = context.get("brief") or {}
    if brief.get("still_wrong"):
        lines.append(f"What is still wrong: {brief['still_wrong']}")
    if brief.get("advice"):
        lines.append(f"Advice for the next visit: {brief['advice']}")
    return redact_contact(" ".join(lines))[:chars]

