"""Suggestions for the lead that never decide anything (K12, S-6 and S-7).

- threshold: the duplicate threshold the cases the lead approved would support (`calibrate.suggest`, task 695).
  The lead applies it on the settings screen, or not. Nothing here changes a setting.
- duplicates: pairs of learned fixes that are close but under the threshold. A model, when one is selected, says
  whether they look like the same fix. It only suggests: the lead merges or rejects in Approvals.
Every function here only reads.
"""
from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction
from app.modules.learning import calibrate
from app.modules.learning.service import cosine

SYSTEM = RlsContext.system()
APPROVED = ("probation", "active", "demoted")  # statuses a lead's approval leads to
MOST = 40
BORDERLINE_FROM = 0.85


def _approved_fixes(engine: Engine) -> list[dict]:
    with rls_transaction(engine, SYSTEM) as conn:
        rows = conn.execute(text(
            "SELECT case_id, fault_id, fix FROM app.resolved_cases WHERE status = ANY(:s) AND published_at IS NOT NULL "
            "AND fix IS NOT NULL ORDER BY published_at DESC, case_id LIMIT :n"), {"s": list(APPROVED), "n": MOST}).all()
    return [dict(r._mapping) for r in rows]


def threshold(engine: Engine, config, embedder) -> dict:
    current = float(config.get("learning.duplicate_similarity_threshold"))
    fixes = _approved_fixes(engine)
    if len(fixes) < 2:
        return {"current": current, "suggested": None, "based_on": len(fixes),
                "why": "Needs at least two fixes you approved."}
    found = calibrate.suggest(calibrate.pairs([f["fix"] for f in fixes]), embedder)
    suggested = found["threshold"]
    why = (f"{found['same_found']} of {found['same_total']} reworded copies would still be caught, and none of "
           f"{found['different_total']} different pairs would be merged.") if suggested else "Not enough pairs."
    return {"current": current, "suggested": suggested, "based_on": len(fixes), "why": why}


def duplicates(engine: Engine, config, embedder, llm=None, most: int = 5) -> list[dict]:
    limit = float(config.get("learning.duplicate_similarity_threshold"))
    fixes = _approved_fixes(engine)
    vectors = embedder.embed([f["fix"] for f in fixes]) if fixes else []
    close = []
    for i, first in enumerate(fixes):
        for j in range(i + 1, len(fixes)):
            second = fixes[j]
            if first["fault_id"] != second["fault_id"]:
                continue
            similarity = cosine(vectors[i], vectors[j])
            if BORDERLINE_FROM <= similarity < limit:
                close.append({"case_id": first["case_id"], "similar_to": second["case_id"],
                              "similarity": round(similarity, 3)})
    close = sorted(close, key=lambda x: -x["similarity"])[:most]
    for pair in close:
        pair["model_says"] = _ask(llm, fixes, pair) if llm is not None else None
    return close


def _ask(llm, fixes: list[dict], pair: dict) -> str | None:
    """"same", "different" or None. A model that fails says nothing."""
    text_of = {f["case_id"]: f["fix"] for f in fixes}
    try:
        reply = llm.complete([
            {"role": "system", "content": "Answer with one word: same or different."},
            {"role": "user", "content": f"Fix A: {text_of[pair['case_id']]}\nFix B: {text_of[pair['similar_to']]}\n"
                                        "Is this the same fix?"}]).text.strip().lower()
    except Exception:  # noqa: BLE001  a suggestion is optional; the page still shows
        return None
    if reply.startswith("same"):
        return "same"
    if reply.startswith("different"):
        return "different"
    return None
