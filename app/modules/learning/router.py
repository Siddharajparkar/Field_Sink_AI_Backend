"""Learning module routes: the read-only report. Phase 0: counts come from the fixture cases."""
from collections import Counter
from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import text

from app.core.contract import guard
from app.core.deps import get_engine
from app.core.fixtures import NOW, load
from app.db.rls import RlsContext, rls_transaction

router = APIRouter(tags=["lead"])


@router.get("/learning/report", operation_id="getLearningReport", dependencies=guard("getLearningReport"))
def get_learning_report():
    if engine := get_engine():
        with rls_transaction(engine, RlsContext.system()) as conn:
            rows = conn.execute(text("SELECT status, count(*) AS n FROM app.resolved_cases GROUP BY status")).all()
        return {"counts": {r.status: r.n for r in rows}, "generated_at": datetime.now(UTC).isoformat()}
    return {"counts": dict(Counter(c["status"] for c in load("resolved_cases"))), "generated_at": NOW}
