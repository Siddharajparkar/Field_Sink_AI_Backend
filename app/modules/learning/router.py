"""Learning module routes: approvals, the read-only report and the lead's Learning page (K12)."""
from collections import Counter
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.core.contract import contract_roles, guard
from app.core.deps import get_config_service, get_engine
from app.core.fixtures import NOW, load
from app.core.security import Claims
from app.core.settings import get_settings
from app.db.rls import RlsContext, rls_transaction
from app.modules.learning import gates, recency, service, suggest
from app.modules.retrieval.fastpath import breaker
from app.modules.retrieval.fastpath import service as fastpath
from app.providers import registry

router = APIRouter(tags=["lead"])
DECIDE = contract_roles("decideLearnedFix")


class Decision(BaseModel):
    approve: bool


@router.get("/learning/approvals", operation_id="listLearnedFixes", dependencies=guard("listLearnedFixes"))
def list_learned_fixes():
    engine = get_engine()
    return {"items": gates.pending(engine) if engine else []}


@router.post("/learning/approvals/{id}/decide", operation_id="decideLearnedFix")
def decide_learned_fix(id: str, body: Decision, claims: Claims = Depends(DECIDE)):
    engine = get_engine()
    if engine is None:
        raise HTTPException(404, f"Nothing is waiting with id {id}")
    try:
        return gates.decide(engine, id, body.approve, claims.sub, registry.get_adapter("embedder"),
                            get_settings().database_url_ingest)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except (ValueError, PermissionError) as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/learning/cases", operation_id="listLearnedCases", dependencies=guard("listLearnedCases"))
def list_learned_cases():
    if engine := get_engine():
        return {"items": service.recent_cases(engine)}
    return {"items": []}


@router.get("/learning/report", operation_id="getLearningReport", dependencies=guard("getLearningReport"))
def get_learning_report():
    if engine := get_engine():
        with rls_transaction(engine, RlsContext.system()) as conn:
            rows = conn.execute(text("SELECT status, count(*) AS n FROM app.resolved_cases GROUP BY status")).all()
        return {"counts": {r.status: r.n for r in rows}, "generated_at": datetime.now(UTC).isoformat()}
    return {"counts": dict(Counter(c["status"] for c in load("resolved_cases"))), "generated_at": NOW}


@router.get("/learning/overview", operation_id="getLearningOverview", dependencies=guard("getLearningOverview"))
def get_learning_overview():
    """Everything the lead needs on one page. It only reads: the suggestions are for the lead to act on."""
    engine = get_engine()
    if engine is None:
        raise HTTPException(503, "No database")
    config = get_config_service()
    with rls_transaction(engine, RlsContext.system()) as conn:
        funnel = {r.status: r.n for r in conn.execute(text(
            "SELECT status, count(*) AS n FROM app.resolved_cases GROUP BY status"))}
        funnel["stale"] = conn.execute(text("SELECT count(*) FROM app.resolved_cases WHERE stale")).scalar()
        funnel["lessons_waiting"] = conn.execute(text(
            "SELECT count(*) FROM app.lessons WHERE status = 'candidate' "
            "AND (gate_results->>'awaiting_approval') = 'true'")).scalar()
        funnel["lessons_active"] = conn.execute(text(
            "SELECT count(*) FROM app.lessons WHERE status = 'active'")).scalar()
        tiers = {r.tier: r.n for r in conn.execute(text(
            "SELECT tier, count(*) AS n FROM app.copilot_messages WHERE role = 'assistant' AND tier IS NOT NULL "
            "AND created_at >= now() - interval '30 days' GROUP BY tier"))}
    seen = breaker.failure_rates(engine, int(config.get("learning.breaker_window_days")))
    window, _ = recency.settings(config)
    with rls_transaction(engine, RlsContext.system()) as conn:
        recent_cases = conn.execute(text(
            "SELECT count(*) FROM app.resolved_cases WHERE status IN ('probation', 'active') "
            "AND last_confirmed_at >= now() - make_interval(days => :d)"), {"d": window}).scalar()
        older_cases = conn.execute(text(
            "SELECT count(*) FROM app.resolved_cases WHERE status IN ('probation', 'active') "
            "AND (last_confirmed_at IS NULL OR last_confirmed_at < now() - make_interval(days => :d))"), {"d": window}).scalar()
        replaced = conn.execute(text("SELECT count(*) FROM app.resolved_cases WHERE superseded_by IS NOT NULL")).scalar()
        last = conn.execute(text("SELECT at, after FROM app.audit_log WHERE action = 'learning.refresh' "
                                 "ORDER BY at DESC LIMIT 1")).first()
    ran = (last.after or {}) if last else {}
    refresh = {"enabled": bool(config.get("learning.refresh_enabled")), "window_days": window,
               "last_run_at": last.at.isoformat() if last else None, "new_candidates": int(ran.get("queued", 0)),
               "superseded": int(ran.get("superseded", 0)), "recent_cases": recent_cases, "older_cases": older_cases,
               "replaced_cases": replaced}
    embedder = registry.get_adapter("embedder")
    llm = None if registry.is_fake("llm", registry.selected()["llm"]) else registry.get_adapter("llm")
    return {
        "funnel": funnel,
        "refresh": refresh,
        "cases": service.recent_cases(engine),
        "fast_path": {
            "enabled": bool(config.get("flags.fastpath_enabled")),
            "disagreement": fastpath.shadow_report(engine),
            "window_days": int(config.get("learning.breaker_window_days")),
            "failure_limit": float(config.get("learning.breaker_failure_rate")),
            "followed": seen["total"], "failed": seen["failed"], "failure_rate": round(seen["rate"], 3),
            "last_switched_off": breaker.last_trip(engine),
        },
        "answers_by_tier": tiers,
        "suggestions": {"threshold": suggest.threshold(engine, config, embedder),
                        "duplicates": suggest.duplicates(engine, config, embedder, llm)},
        "generated_at": datetime.now(UTC).isoformat(),
    }
