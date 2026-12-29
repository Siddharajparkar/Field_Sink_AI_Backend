"""Recent confirmed fixes first, older fixes kept (the 120-day learning refresh).

A learned fix is "recent" when a followed success or the lead's approval confirmed it inside the window
(`learning.window_days`) and it has at least one followed success. Nothing is hidden: older fixes are ranked after the
recent ones, and a fix marked `superseded_by` a newer one comes after both. `learning.recency_weight` is how much a
recent confirmation lifts a fix (0 switches the lifting off).
"""
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from app.core.deps import get_config_service


def settings(config=None) -> tuple[int, float]:
    """(window in days, recency weight) from the configuration."""
    config = config or get_config_service()
    return int(config.get("learning.window_days") or 120), float(config.get("learning.recency_weight") or 0.0)


def is_recent(last_confirmed_at: datetime | None, successes: int, window_days: int, weight: float,
              now: datetime | None = None) -> bool:
    if weight <= 0 or last_confirmed_at is None or successes < 1:
        return False
    return last_confirmed_at >= (now or datetime.now(UTC)) - timedelta(days=window_days)


def rank_key(recent: bool, superseded_by: str | None) -> tuple[bool, bool]:
    """Sorts replaced fixes last, then older fixes, then recent ones first. Put it before any other ordering key."""
    return (bool(superseded_by), not recent)


def boost_hits(conn, hits: list, config=None) -> list:
    """Lift the passages of recent learned cases in a search result (a bounded boost); manuals are untouched. The
    result is the same passages, re-sorted. Nothing is added or removed."""
    ids = {h.doc_id[len("case-"):]: h for h in hits if h.doc_id.startswith("case-")}
    if not ids:
        return hits
    window_days, weight = settings(config)
    if weight <= 0:
        return hits
    rows = conn.execute(text(
        "SELECT case_id, last_confirmed_at, success_count FROM app.resolved_cases WHERE case_id = ANY(:ids)"),
        {"ids": list(ids)}).all()
    lifted = {r.case_id for r in rows if is_recent(r.last_confirmed_at, r.success_count, window_days, weight)}
    if not lifted:
        return hits
    out = [replace(h, score=h.score * (1 + weight)) if h.doc_id[len("case-"):] in lifted else h for h in hits]
    return sorted(out, key=lambda h: -h.score)
