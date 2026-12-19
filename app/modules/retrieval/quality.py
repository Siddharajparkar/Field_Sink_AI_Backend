"""Retrieval check (I-7, tasks 546 and 601): do real questions find the right document?

The hit rates are recall at 3 and at 8 (each question names one right document); MRR is the mean of 1 / rank of
that document (1.0 means it is always first).

The questions come from the held-out tickets in eval/ticket_ground_truth.json: each names the fault and the
document (and section) the engineer should follow. A question passes "top 3" when that document is among the
first three results, "top 8" when it is among the first eight (what the Copilot reads).

With the fake embedder only the keyword half of the search means anything, so the numbers are a floor. The real
numbers come from the Azure run (A1).

K10 adds: whether a passage-quoting answer passes the Copilot's citation checks, whether out-of-scope questions get
"no source", and the median and slowest time of each tier (tier 1 and 2 over proven cases, tier 3 the manuals).
"""
import json
import statistics
import time
from pathlib import Path

from sqlalchemy import Engine

from app.db.rls import RlsContext
from app.modules.agents import copilot_support
from app.modules.agents.graphs.copilot import verify
from app.modules.retrieval.fastpath import service as fastpath
from app.modules.retrieval.service import search

GROUND_TRUTH = Path(__file__).resolve().parents[3] / "eval" / "ticket_ground_truth.json"


def load_questions(path: Path = GROUND_TRUTH, limit: int | None = None, split: str | None = None) -> list[dict]:
    """One question per held-out ticket that names its procedure document."""
    tickets = json.loads(path.read_text(encoding="utf-8"))["eval.ticket_ground_truth"]
    questions = []
    for t in tickets:
        if not t.get("procedure_primary_doc_id") or (split and t.get("split") != split):
            continue
        questions.append({
            "ticket_id": t["ticket_id"],
            "question": f"{t['fault_code']} {t['fault_title']}: what is the procedure?",
            "model_id": t.get("model_id"),
            "fault_id": t.get("fault_id"),
            "fault_code": t.get("fault_code"),
            "fault_title": t.get("fault_title"),
            "expected_doc": t["procedure_primary_doc_id"],
            "expected_section": t.get("procedure_primary_section") or "",
        })
    return questions[:limit] if limit else questions


def rank_of(doc_ids: list[str], wanted: str) -> int | None:
    """1 for the first result; None when it is not there."""
    for place, doc_id in enumerate(doc_ids, start=1):
        if doc_id == wanted:
            return place
    return None


# questions an engineer might type that no job record or manual can answer; the Copilot must say "no source"
OUT_OF_SCOPE = [
    "Who won the football match yesterday?",
    "What is the weather in Pune tomorrow?",
    "Write me a poem about the sea",
    "What is the share price of the company?",
    "Can you book me a flight to Delhi?",
    "Tell me a joke about engineers",
    "What is the capital of France?",
    "Translate good morning into Spanish",
]


def _median(values: list[int]) -> float:
    return statistics.median(values) if values else 0


def _cites_cleanly(hits) -> bool:
    """An answer that quotes the first passage and cites it as [S1] passes the Copilot's checks (plumbing only;
    a real model's own wording is scored in the Azure run)."""
    if not hits:
        return False
    first_line = next((line.strip() for line in hits[0].text.splitlines() if len(line.split()) >= 3), "")
    return bool(first_line) and not verify.check(f"{first_line} [S1]", [h.text for h in hits], "")


def check(engine: Engine, embedder, questions: list[dict], top_k: int = 8, reranker=None) -> dict:
    """Ask every question as the lead (who may read everything) and score the results. `reranker` (K11): the one
    to try; None uses the selected one (ADAPTERS__RERANKER)."""
    lead = RlsContext(role="lead", user_id="retrieval-check")
    rows = []
    for q in questions:
        started = time.perf_counter()
        hits = search(engine, lead, q["question"], embedder, top_k=top_k, reranker=reranker,
                      product_hint=q.get("model_id"))
        took_ms = round((time.perf_counter() - started) * 1000)
        place = rank_of([h.doc_id for h in hits], q["expected_doc"])
        section_found = any(h.doc_id == q["expected_doc"] and (h.section_ref or "") == q["expected_section"]
                            for h in hits)
        tier_ms = {}
        if q.get("model_id") and q.get("fault_id"):
            started = time.perf_counter()
            fastpath.tier1(engine, lead, q["model_id"], q["fault_id"], q["question"])
            tier_ms["tier1"] = round((time.perf_counter() - started) * 1000)
            started = time.perf_counter()
            fastpath.tier2(engine, lead, q["question"], embedder, q["model_id"], q["fault_id"])
            tier_ms["tier2"] = round((time.perf_counter() - started) * 1000)
        rows.append({**q, "rank": place, "top3": place is not None and place <= 3,
                     "top8": place is not None and place <= 8, "section_found": section_found, "ms": took_ms,
                     "cites_cleanly": _cites_cleanly(hits), "tier_ms": tier_ms})
    count = len(rows) or 1
    times = [r["ms"] for r in rows] or [0]
    # out of scope: the Copilot's topic gate must find nothing to say, for a job like each question's
    sample = questions[0] if questions else {}
    facts = {"job": {"summary": sample.get("fault_title") or "", "model_name": ""},
             "fault": {"title": sample.get("fault_title"), "code": sample.get("fault_code")}}
    answered_anyway = [q for q in OUT_OF_SCOPE if copilot_support.on_topic(q, facts)]
    tiers = {}
    for tier in ("tier1", "tier2"):
        values = [r["tier_ms"][tier] for r in rows if tier in r["tier_ms"]]
        tiers[tier] = {"median_ms": _median(values), "slowest_ms": max(values, default=0)}
    tiers["tier3"] = {"median_ms": statistics.median(times), "slowest_ms": max(times)}
    return {
        "questions": len(rows),
        "top3_hit_rate": round(sum(r["top3"] for r in rows) / count, 3),
        "top8_hit_rate": round(sum(r["top8"] for r in rows) / count, 3),
        "mrr": round(sum(1 / r["rank"] for r in rows if r["rank"]) / count, 3),
        "section_hit_rate": round(sum(r["section_found"] for r in rows) / count, 3),
        "median_ms": statistics.median(times),
        "slowest_ms": max(times),
        "citation_pass_rate": round(sum(r["cites_cleanly"] for r in rows) / count, 3),
        "out_of_scope": len(OUT_OF_SCOPE),
        "out_of_scope_no_source_rate": round(1 - len(answered_anyway) / len(OUT_OF_SCOPE), 3),
        "out_of_scope_answered": answered_anyway,
        "tiers": tiers,
        "missed": [r["ticket_id"] for r in rows if not r["top8"]],
        "rows": rows,
    }


def summary(report: dict) -> str:
    found = (f"{report['questions']} questions: right document in top 3 {report['top3_hit_rate']:.0%}, "
             f"in top 8 {report['top8_hit_rate']:.0%}, MRR {report['mrr']}, right section {report['section_hit_rate']:.0%}; "
             f"median {report['median_ms']} ms, slowest {report['slowest_ms']} ms")
    checks = (f"citations pass the checks: {report['citation_pass_rate']:.0%}; out-of-scope questions with no "
              f"source: {report['out_of_scope_no_source_rate']:.0%} of {report['out_of_scope']}")
    lines = [found, checks]
    for tier, numbers in report["tiers"].items():
        lines.append(f"{tier}: median {numbers['median_ms']} ms, slowest {numbers['slowest_ms']} ms")
    return "\n".join(lines)
