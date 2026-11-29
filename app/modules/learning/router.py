"""Learning module routes: the read-only report. Phase 0: counts come from the fixture cases."""
from collections import Counter

from fastapi import APIRouter

from app.core.contract import guard
from app.core.fixtures import NOW, load

router = APIRouter(tags=["lead"])


@router.get("/learning/report", operation_id="getLearningReport", dependencies=guard("getLearningReport"))
def get_learning_report():
    return {"counts": dict(Counter(c["status"] for c in load("resolved_cases"))), "generated_at": NOW}
