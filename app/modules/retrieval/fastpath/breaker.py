"""Circuit breaker for the fast path (K12, plan task 703).

It looks at the followed fast-path fixes of the last days (tier fast1 or fast2) and what happened:
- one case that keeps failing is put under caution, so the gate stops offering it at once
- when too many of all of them fail, the fast path switches itself off (flags.fastpath_enabled = false) and the
  leads are told. Only a person switches it back on (the lead's settings screen); the breaker never does.
"""
import logging
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction

log = logging.getLogger(__name__)
SYSTEM = RlsContext.system()
ACTOR = "system:circuit-breaker"

_OUTCOMES = """
SELECT r.resolved_case_id AS case_id, o.worked
FROM app.recommendation_outcomes o JOIN app.recommendations r ON r.rec_id = o.rec_id
WHERE r.tier IN ('fast1', 'fast2') AND o.followed AND r.created_at >= now() - make_interval(days => :days)
"""


def failure_rates(engine: Engine, days: int) -> dict:
    """{"total", "failed", "rate", "cases": {case_id: (total, failed)}} for the window."""
    with rls_transaction(engine, SYSTEM) as conn:
        rows = conn.execute(text(_OUTCOMES), {"days": days}).all()
    cases = {}
    for row in rows:
        total, failed = cases.get(row.case_id, (0, 0))
        cases[row.case_id] = (total + 1, failed + (0 if row.worked else 1))
    failed = sum(1 for r in rows if not r.worked)
    return {"total": len(rows), "failed": failed, "rate": failed / len(rows) if rows else 0.0, "cases": cases}


def check(engine: Engine, config, notify=None, audit=None) -> dict:
    """Run the breaker once. Returns what it saw and did. Safe to run often."""
    days = int(config.get("learning.breaker_window_days"))
    limit = float(config.get("learning.breaker_failure_rate"))
    least = int(config.get("learning.breaker_min_outcomes"))
    seen = failure_rates(engine, days)
    cautioned = []
    for case_id, (total, failed) in seen["cases"].items():
        if case_id and total >= 3 and failed / total >= limit:
            with rls_transaction(engine, SYSTEM) as conn:
                changed = conn.execute(text("UPDATE app.resolved_cases SET caution = true "
                                            "WHERE case_id = :c AND NOT caution"), {"c": case_id}).rowcount
            if changed:
                cautioned.append(case_id)
    tripped = False
    if seen["total"] >= least and seen["rate"] >= limit and config.get("flags.fastpath_enabled"):
        config.set("flags.fastpath_enabled", False, actor=ACTOR,
                   reason=f"{seen['failed']} of {seen['total']} fast-path fixes failed in {days} days")
        tripped = True
        _tell_leads(notify, f"The fast path switched itself off: {seen['failed']} of {seen['total']} proven fixes "
                            f"failed in the last {days} days. Check the Learning page, then switch it back on in "
                            "Settings.")
    if cautioned:
        _tell_leads(notify, f"{len(cautioned)} proven fix(es) kept failing and are no longer offered first: "
                            + ", ".join(cautioned))
    return {**seen, "cases": len(seen["cases"]), "cautioned": cautioned, "tripped": tripped,
            "checked_at": datetime.now(UTC).isoformat()}


def _tell_leads(notify, message: str) -> None:
    try:
        if notify is None:
            from app.modules.notifications import service as notifications

            notify = notifications.get_service().notify_role
        notify("lead", "escalation", message)
    except Exception:
        log.exception("could not tell the leads about the circuit breaker")


def last_trip(engine: Engine) -> dict | None:
    """When the breaker last switched the fast path off, and why (the configuration history keeps both)."""
    with rls_transaction(engine, SYSTEM) as conn:
        row = conn.execute(text(
            "SELECT * FROM app.config_history WHERE key = 'flags.fastpath_enabled' AND changed_by = :a "
            "ORDER BY version DESC LIMIT 1"), {"a": ACTOR}).first()
    if row is None:
        return None
    when = getattr(row, "changed_at", None) or getattr(row, "at", None)
    return {"at": when.isoformat() if when else None, "reason": row.reason}
