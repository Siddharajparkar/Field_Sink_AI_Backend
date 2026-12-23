"""Triage graph (tasks 172, 173, 175, 725): diagnose the fault, estimate the work, check the estimate.

The graph is pure: the triage service (app/modules/agents/triage.py) gives it the ticket and the fault table and
does the writing. The model may only CHOOSE one of the known fault codes of this machine; every number comes from
the parts and root-cause tables and the labour rate set by the admin, so no price can be invented.
The model also does the arithmetic, but only through the calculator tool (decision D-020): it asks for each sum,
product and division, then Python checks the answer again from the facts before anything is routed.
"""
import json
import logging
import re
from decimal import Decimal

from langgraph.graph import END, START, StateGraph

from app.core import prompts
from app.modules.agents.graphs.intake.rules import highest
from app.modules.agents.graphs.triage.tools import Calculator
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, note, traced

log = logging.getLogger(__name__)
PROMPT = "triage/diagnose.md"
ESTIMATE_PROMPT = "triage/estimate.md"
MAX_HOURS = Decimal(100)
CENT = Decimal("0.01")
SEVERITY_AS_PRIORITY = {"major": "high", "minor": "low"}  # the dataset's words for fault severity


class TriageState(BaseState, total=False):
    summary: str
    priority: str
    faults: list[dict]  # {"fault_id", "code", "title", "severity", "hours": [..], "parts": [{"qty","unit_cost",..}]}
    labour_rate: float | None
    max_retries: int
    max_rounds: int  # calculator rounds the model may use for one estimate
    passages: list[dict]  # knowledge search hits: {"chunk_id", "text"}
    fault: dict | None
    closest: dict | None  # when no fault is certain: the known fault the knowledge base points to
    estimate: dict | None
    working: list[dict]  # every calculator call the model made: {tool, args, result}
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


COMMON = {"this", "that", "since", "there", "have", "from", "when", "just", "with", "were", "been", "then", "also"}


def closest_fault(summary: str, faults: list[dict], passages: list[dict]) -> dict | None:
    """The best-ranked knowledge hit that is the record of one of this machine's faults and shares at least one real
    word with what was said. Only a pointer for the lead and the engineer: it is never used for an estimate."""
    known = {f["fault_id"]: f for f in faults}
    said = _words(summary) - COMMON
    for passage in passages:  # the search returns them best first
        fault_id = passage["chunk_id"].removeprefix("fault-").split(":")[0]
        if passage["chunk_id"].startswith("fault-") and fault_id in known and said & _words(passage["text"]):
            return known[fault_id]
    return None


def missing_facts(fault: dict, labour_rate: float | None) -> str | None:
    """Why the estimate cannot even be started (a fact is not recorded), or None. This is not arithmetic."""
    if labour_rate is None:
        return "the labour rate is not set (estimate.labour_rate_per_hour)"
    if not fault["hours"]:
        return "no typical repair hours are recorded for this fault"
    if any(p["unit_cost"] is None for p in fault["parts"]):
        return "a needed part has no price"
    return None


def facts_for_the_model(fault: dict, labour_rate: float) -> dict:
    return {"hours": fault["hours"], "labour_rate": labour_rate,
            "parts": [{"part_no": p["part_no"], "qty": p["qty"], "unit_cost": p["unit_cost"]} for p in fault["parts"]]}


def read_estimate(said: dict, fault: dict) -> dict:
    """The estimate the model wrote, in the shape the rest of the system uses. ValueError if it is incomplete."""
    try:
        totals = {line["part_no"]: float(line["total"]) for line in said["parts"]}
        lines = [{**p, "total": totals.get(p["part_no"])} for p in fault["parts"]]
        if set(totals) - {p["part_no"] for p in fault["parts"]}:
            raise ValueError("a part that is not part of this fault")
        return {"hours": float(said["hours"]), "labour": float(said["labour"]), "parts": lines,
                "parts_total": float(said["parts_total"]), "total": float(said["total"])}
    except (KeyError, TypeError) as exc:
        raise ValueError(f"the estimate is incomplete ({exc})") from exc


def check_estimate(estimate: dict, fault: dict, labour_rate: float) -> str | None:
    """Python's check of the model's numbers: everything is recomputed from the facts. Returns what is wrong, or None."""
    wanted = {p["part_no"]: (Decimal(str(p["unit_cost"])) * p["qty"]).quantize(CENT) for p in fault["parts"]}
    if {line["part_no"] for line in estimate["parts"]} != set(wanted):
        return "the parts differ from the parts of this fault"
    if any(line["total"] is None or Decimal(str(line["total"])) != wanted[line["part_no"]] for line in estimate["parts"]):
        return "a part's line total is not its unit cost times its quantity"
    parts = sum(wanted.values(), Decimal(0))
    hours = Decimal(str(estimate["hours"]))
    if not 0 < hours <= MAX_HOURS:
        return "the hours are out of range"
    recorded = fault["hours"]
    if hours != (sum(Decimal(str(h)) for h in recorded) / len(recorded)).quantize(CENT):
        return "the hours are not the average of the recorded hours"
    if Decimal(str(estimate["parts_total"])) != parts:
        return "the parts total is not the sum of the part lines"
    labour = (hours * Decimal(str(labour_rate))).quantize(CENT)
    if Decimal(str(estimate["labour"])) != labour:
        return "the labour is not the hours times the labour rate"
    if Decimal(str(estimate["total"])) != labour + parts:
        return "the total does not add up"
    return None


def _json(text: str) -> dict | None:
    try:
        found = json.loads(text[text.find("{"):text.rfind("}") + 1])
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def build(llm, checkpointer=None, *, model: str | None = None, calculator=None):
    llm = metered(llm)
    calculator = calculator or Calculator()

    def step(state: TriageState, name: str, **changes) -> TriageState:
        return {**changes, "path": [*state.get("path", []), name]}

    def diagnose(state: TriageState) -> TriageState:
        faults, summary = state.get("faults", []), state.get("summary") or state.get("input", "")
        passages = state.get("passages", [])
        fault = match_fault(summary, faults) or match_knowledge(summary, faults, passages)
        found = "".join(f"\n- {p['text'][:400]}" for p in passages[:5])
        known = {f["fault_id"]: f for f in faults}
        unreachable = False
        for _ in range(1 + state.get("max_retries", 2)):
            if fault or not faults:
                break
            listing = "\n".join(f"{f['fault_id']}: {f['code']} {f.get('title') or ''}"
                                + (f" (possible causes: {'; '.join(f['causes'])})" if f.get("causes") else "")
                                for f in faults)
            try:
                reply = llm.complete([
                    {"role": "system", "content": prompts.load(PROMPT)},
                    {"role": "user", "content": f"FAULTS:\n{listing}\nCUSTOMER SAYS:\n{summary}"
                     + (f"\nKNOWLEDGE BASE PASSAGES:{found}" if found else "")},
                ], model=model).text
            except Exception:
                log.warning("the model could not be reached for the diagnosis", exc_info=True)
                unreachable = True
                break
            try:
                chosen = json.loads(reply[reply.find("{"):reply.rfind("}") + 1])["fault_id"]
            except (ValueError, KeyError, TypeError):
                continue
            if chosen is None:
                break
            fault = known.get(chosen)  # a made-up id is refused and asked again
        closest = None if fault else closest_fault(summary, faults, passages)
        reason = None if fault else ("the model could not be reached to identify the fault" if unreachable
                                     else "the fault could not be identified from the description")
        if closest:
            reason += f"; the closest known fault is {closest['code']} {closest.get('title') or ''}".rstrip()
        return step(state, "diagnose", fault=fault, closest=closest, review_reason=reason)

    def calculate(fault: dict, labour_rate: float, max_rounds: int, max_retries: int) -> tuple[dict | None, str, list]:
        """The model works the estimate out with calculator calls; Python checks it. (estimate, problem, working)."""
        messages = [{"role": "system", "content": prompts.load(ESTIMATE_PROMPT)},
                    {"role": "user", "content": "FACTS:\n" + json.dumps(facts_for_the_model(fault, labour_rate))}]
        working: list[dict] = []
        problem = "the model did not finish the calculation"
        for _ in range(1 + max_retries):
            said = None
            for _round in range(max_rounds):
                try:
                    reply = llm.complete(messages, model=model).text
                except Exception:
                    log.warning("the model could not be reached for the estimate", exc_info=True)
                    return None, "the model could not be reached", working
                messages.append({"role": "assistant", "content": reply})
                asked = _json(reply) or {}
                if isinstance(asked.get("estimate"), dict):
                    said = asked["estimate"]
                    break
                calls = asked.get("calls")
                if not isinstance(calls, list) or not calls:
                    messages.append({"role": "user", "content": 'Reply with JSON only: {"calls": [...]} or {"estimate": {...}}.'})
                    continue
                results = []
                for call in calls[:20]:
                    call = call if isinstance(call, dict) else {}
                    args = call.get("args") if isinstance(call.get("args"), dict) else {}
                    result = calculator.run(str(call.get("tool")), args)
                    working.append({"tool": call.get("tool"), "args": args, "result": result})
                    results.append(result)
                messages.append({"role": "user", "content": "RESULTS: " + json.dumps(results)})
            if said is None:
                problem = "the model did not finish the calculation"
                break
            try:
                result = read_estimate(said, fault)
                problem = check_estimate(result, fault, labour_rate) or ""
            except (ValueError, ArithmeticError) as exc:
                result, problem = None, str(exc)
            if not problem:
                return result, "", working
            messages.append({"role": "user", "content": f"The estimate failed this check: {problem}. "
                             "Work it out again with the calculator tools."})
        return None, problem, working

    def estimate(state: TriageState) -> TriageState:
        fault = state.get("fault")
        if not fault:
            return step(state, "estimate", estimate=None)
        reason = missing_facts(fault, state.get("labour_rate"))
        if reason:
            return step(state, "estimate", estimate=None, review_reason=reason)
        result, problem, working = calculate(fault, state["labour_rate"], state.get("max_rounds", 8),
                                             state.get("max_retries", 2))
        note(calculator_calls=len(working), estimate_checked=result is not None)
        return step(state, "estimate", estimate=result, working=working,
                    review_reason=None if result else f"the estimate could not be worked out and checked: {problem}")

    def check(state: TriageState) -> TriageState:
        fault, result = state.get("fault"), state.get("estimate")
        reason = state.get("review_reason")
        if result and not reason:
            reason = check_estimate(result, fault, state["labour_rate"])
        level = str((fault or {}).get("severity") or "").lower()
        level = SEVERITY_AS_PRIORITY.get(level, level)
        priority = highest(state.get("priority") or "medium", level)
        guess = None if fault else state.get("closest")
        action = {"type": "needs_review", "reason": reason, "priority": priority,
                  "fault_id": (fault or guess or {}).get("fault_id"), "guessed": bool(guess)}
        if result and not reason:
            action = {"type": "route", "priority": priority, "fault_id": fault["fault_id"],
                      "est_cost": result["total"], "est_hours": result["hours"],
                      "parts": [{"part_no": p["part_no"], "qty": p["qty"]} for p in (result.get("parts") or [])]}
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
