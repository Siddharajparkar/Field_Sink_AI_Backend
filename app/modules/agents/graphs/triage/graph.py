"""Triage graph (tasks 172, 173, 175, 725): diagnose the fault, estimate the work, check the estimate.

The graph is pure: the triage service (app/modules/agents/triage.py) gives it the ticket and the fault table and
does the writing. The model may only CHOOSE one of the known fault codes of this machine; every number comes from
the parts and root-cause tables and the labour rate set by the admin, so no price can be invented.
"""
import json
import re
from decimal import Decimal
from pathlib import Path

from langgraph.graph import END, START, StateGraph

from app.modules.agents.graphs.intake.rules import highest
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = Path(__file__).resolve().parents[5] / "prompts" / "triage" / "diagnose.md"
MAX_HOURS = Decimal(100)
CENT = Decimal("0.01")
SEVERITY_AS_PRIORITY = {"major": "high", "minor": "low"}  # the dataset's words for fault severity


class TriageState(BaseState, total=False):
    summary: str
    priority: str
    faults: list[dict]  # {"fault_id", "code", "title", "severity", "hours": [..], "parts": [{"qty","unit_cost",..}]}
    labour_rate: float | None
    max_retries: int
    passages: list[dict]  # knowledge search hits: {"chunk_id", "text"}
    fault: dict | None
    estimate: dict | None
    review_reason: str | None
    action: dict


def _words(text: str) -> set[str]:
    return {w[:5] for w in re.findall(r"[a-z]{3,}", text.lower())} - {"the", "and", "not", "for", "with"}


def match_fault(summary: str, faults: list[dict]) -> dict | None:
    """By rules: the code written in the text, else the one title that shares the most words. A tie is no answer."""
    for fault in faults:
        if re.search(rf"(?<![\w-]){re.escape(fault['code'])}(?![\w-])", summary, re.IGNORECASE):
            return fault
    said = _words(summary)
    scores = sorted(((len(said & _words(f.get("title") or "")), i) for i, f in enumerate(faults)), reverse=True)
    if not scores or scores[0][0] == 0 or (len(scores) > 1 and scores[1][0] == scores[0][0]):
        return None
    return faults[scores[0][1]]


def match_knowledge(summary: str, faults: list[dict], passages: list[dict]) -> dict | None:
    """The fault whose own knowledge record (chunk fault-<id>:<cause>) shares the most words with what was said.
    At least two words, and no tie, so a weak resemblance is left for the model or the lead."""
    said = _words(summary)
    best: dict[str, int] = {}
    for passage in passages:
        for fault in faults:
            if passage["chunk_id"].startswith(f"fault-{fault['fault_id']}:"):
                body = passage["text"].split("\n", 1)[-1]  # the first line is the record's title
                body = body.replace("Cause:", " ").replace("Fix:", " ")
                best[fault["fault_id"]] = max(best.get(fault["fault_id"], 0), len(said & _words(body)))
    ranked = sorted(best.items(), key=lambda item: -item[1])
    if not ranked or ranked[0][1] < 2 or (len(ranked) > 1 and ranked[1][1] == ranked[0][1]):
        return None
    return next(f for f in faults if f["fault_id"] == ranked[0][0])


def work_out(fault: dict, labour_rate: float | None) -> tuple[dict | None, str | None]:
    """(estimate, None), or (None, why a person has to do it)."""
    if labour_rate is None:
        return None, "the labour rate is not set (estimate.labour_rate_per_hour)"
    if not fault["hours"]:
        return None, "no typical repair hours are recorded for this fault"
    if any(p["unit_cost"] is None for p in fault["parts"]):
        return None, "a needed part has no price"
    hours = (sum(Decimal(str(h)) for h in fault["hours"]) / len(fault["hours"])).quantize(CENT)
    lines = [{**p, "total": float((Decimal(str(p["unit_cost"])) * p["qty"]).quantize(CENT))} for p in fault["parts"]]
    parts = sum((Decimal(str(line["total"])) for line in lines), Decimal(0))
    labour = (hours * Decimal(str(labour_rate))).quantize(CENT)
    return {"hours": float(hours), "labour": float(labour), "parts": lines, "parts_total": float(parts),
            "total": float(labour + parts)}, None


def check_estimate(estimate: dict, fault: dict, labour_rate: float) -> str | None:
    """Recompute from the facts. Returns what is wrong, or None."""
    known = {p["part_no"]: Decimal(str(p["unit_cost"])) * p["qty"] for p in fault["parts"]}
    if {line["part_no"] for line in estimate["parts"]} != set(known):
        return "the parts differ from the parts of this fault"
    parts = sum(known.values(), Decimal(0)).quantize(CENT)
    hours = Decimal(str(estimate["hours"]))
    if not 0 < hours <= MAX_HOURS:
        return "the hours are out of range"
    if Decimal(str(estimate["total"])) != (hours * Decimal(str(labour_rate))).quantize(CENT) + parts:
        return "the total does not add up"
    return None


def build(llm, checkpointer=None):
    llm = metered(llm)

    def step(state: TriageState, name: str, **changes) -> TriageState:
        return {**changes, "path": [*state.get("path", []), name]}

    def diagnose(state: TriageState) -> TriageState:
        faults, summary = state.get("faults", []), state.get("summary") or state.get("input", "")
        passages = state.get("passages", [])
        fault = match_fault(summary, faults) or match_knowledge(summary, faults, passages)
        found = "".join(f"\n- {p['text'][:400]}" for p in passages[:5])
        known = {f["fault_id"]: f for f in faults}
        for _ in range(1 + state.get("max_retries", 2)):
            if fault or not faults:
                break
            listing = "\n".join(f"{f['fault_id']}: {f['code']} {f.get('title') or ''}" for f in faults)
            reply = llm.complete([
                {"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
                {"role": "user", "content": f"FAULTS:\n{listing}\nCUSTOMER SAYS:\n{summary}"
                 + (f"\nKNOWLEDGE BASE PASSAGES:{found}" if found else "")},
            ]).text
            try:
                chosen = json.loads(reply[reply.find("{"):reply.rfind("}") + 1])["fault_id"]
            except (ValueError, KeyError, TypeError):
                continue
            if chosen is None:
                break
            fault = known.get(chosen)  # a made-up id is refused and asked again
        reason = None if fault else "the fault could not be identified from the description"
        return step(state, "diagnose", fault=fault, review_reason=reason)

    def estimate(state: TriageState) -> TriageState:
        if not state.get("fault"):
            return step(state, "estimate", estimate=None)
        result, reason = work_out(state["fault"], state.get("labour_rate"))
        return step(state, "estimate", estimate=result, review_reason=reason)

    def check(state: TriageState) -> TriageState:
        fault, result = state.get("fault"), state.get("estimate")
        reason = state.get("review_reason")
        if result and not reason:
            reason = check_estimate(result, fault, state["labour_rate"])
        level = str((fault or {}).get("severity") or "").lower()
        level = SEVERITY_AS_PRIORITY.get(level, level)
        priority = highest(state.get("priority") or "medium", level)
        action = {"type": "needs_review", "reason": reason, "priority": priority,
                  "fault_id": (fault or {}).get("fault_id")}
        if result and not reason:
            action = {"type": "route", "priority": priority, "fault_id": fault["fault_id"],
                      "est_cost": result["total"], "est_hours": result["hours"]}
        output = (f"estimate {action['est_cost']:.2f}" if action["type"] == "route" else f"needs review: {reason}")
        return step(state, "check", action=action, output=output)

    graph = StateGraph(TriageState)
    previous = START
    for name, node in (("diagnose", diagnose), ("estimate", estimate), ("check", check)):
        graph.add_node(name, traced(name, node))
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    return graph.compile(checkpointer=checkpointer)
