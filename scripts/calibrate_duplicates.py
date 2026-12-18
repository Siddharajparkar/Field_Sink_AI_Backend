"""Suggest learning.duplicate_similarity_threshold from the cases in the database. Changes nothing.

    DATABASE_URL=...  python scripts/calibrate_duplicates.py
Run it with the real embedder selected (ADAPTERS__EMBEDDER=azure): the fake one does not understand meaning.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.core.deps import get_engine
from app.db.rls import RlsContext, rls_transaction
from app.modules.learning.calibrate import pairs, suggest
from app.providers import registry


def main() -> int:
    engine = get_engine()
    if engine is None:
        print("Missing environment variable: DATABASE_URL", file=sys.stderr)
        return 1
    with rls_transaction(engine, RlsContext.system()) as conn:
        texts = [f"{r.fix}" for r in conn.execute(text("SELECT fix FROM app.resolved_cases WHERE fix IS NOT NULL"))]
        texts += [r.typical_fix for r in conn.execute(text(
            "SELECT typical_fix FROM svc.root_causes WHERE typical_fix IS NOT NULL LIMIT 100"))]
    result = suggest(pairs(sorted(set(texts))), registry.get_adapter("embedder"))
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
