"""Finish-and-Settle graph. Two nodes, each acting only on what it is given:

draft_log: the engineer's notes become a visit log (summary, hours, the catalogue parts the notes name).
settle:    a confirmed log becomes the plan of what closing the job changes (parts used up, history record).

The graph only decides. The caller (tickets/settle.py) reads the facts and applies the plan through the Tool Gateway.
Nothing is invented: a part is listed only when the notes name it and it is in the catalogue for this fault.
"""
import re

from langgraph.graph import END, START, StateGraph

from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced


class FinishState(BaseState, total=False):
    notes: str
    catalogue: list[dict]  # {"part_id", "part_no", "name"}
    causes: list[dict]  # {"root_cause_id", "description"}
    use_model: bool
    log: dict  # the confirmed log
    draft: dict
    plan: dict
    path: list[str]


def _words(value: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", value.lower()) if len(w) > 3}


def named_parts(notes: str, catalogue: list[dict]) -> list[dict]:
    """The catalogue parts the notes name: by part number, or by the first two words of the part's name."""
    low, found = notes.lower(), []
    for part in catalogue:
        head = " ".join((part.get("name") or "").lower().split(",")[0].split()[:2])
        if (part.get("part_no") or "").lower() in low or (len(head.split()) == 2 and head in low):
            count = re.search(rf"(\d+)\s*(?:x|×|nos?\.?)\s*(?:of\s+)?(?:{re.escape(head)})", low)
            found.append({"part_id": part["part_id"], "part_no": part["part_no"], "name": part["name"],
                          "qty": int(count.group(1)) if count else 1})
    return found


def plan_for(log: dict, catalogue: list[dict]) -> dict:
    """Which catalogue parts the confirmed log uses up (matched by id, number or name) and which it cannot match."""
    by_key = {str(v).strip().lower(): p for p in catalogue
              for v in (p.get("part_id"), p.get("part_no"), p.get("name")) if v}
    used: dict[str, int] = {}
    unknown: list[str] = []
    for item in log.get("parts_used") or []:
        key = str(item.get("part_id") or item.get("part_no") or item.get("name") or "").strip()
        try:
            qty = int(item.get("qty") or 1)
        except (TypeError, ValueError):
            qty = 1
        part = by_key.get(key.lower())
        if part is None:
            unknown.append(key)
        elif qty > 0:
            used[part["part_id"]] = used.get(part["part_id"], 0) + qty
    return {"parts": used, "unmatched": [u for u in unknown if u], "fix": log.get("summary") or "",
            "root_cause_id": log.get("root_cause_id"), "hours": log.get("hours")}


def build(llm, checkpointer=None):
    llm = metered(llm)

    def draft_log(state: FinishState) -> dict:
        path = [*state.get("path", []), "draft_log"]
        notes = " ".join((state.get("notes") or "").split())
        if not notes:
            return {"path": path}
        summary = notes[:500]
        if state.get("use_model"):
            answer = llm.complete([
                {"role": "system", "content": "Rewrite a field engineer's notes as a short visit log. Use only "
                                              "what the notes say. No new facts, parts or times."},
                {"role": "user", "content": notes}])
            summary = answer.text.strip() or summary
        hours = re.search(r"(\d+(?:\.\d+)?)\s*(?:h\b|hrs?\b|hours?\b)", notes, re.IGNORECASE)
        words = _words(notes)
        matching = [c for c in state.get("causes") or [] if len(_words(c.get("description") or "") & words) >= 2]
        return {"path": path, "draft": {
            "summary": summary, "hours": float(hours.group(1)) if hours else None,
            "parts_used": named_parts(notes, state.get("catalogue") or []),
            "root_cause_id": matching[0]["root_cause_id"] if len(matching) == 1 else None,
            "root_cause": matching[0]["description"] if len(matching) == 1 else ""}}

    def settle(state: FinishState) -> dict:
        path = [*state.get("path", []), "settle"]
        if state.get("log") is None:
            return {"path": path}
        return {"path": path, "plan": plan_for(state["log"], state.get("catalogue") or [])}

    graph = StateGraph(FinishState)
    graph.add_node("draft_log", traced("draft_log", draft_log))
    graph.add_node("settle", traced("settle", settle))
    graph.add_edge(START, "draft_log")
    graph.add_edge("draft_log", "settle")
    graph.add_edge("settle", END)
    return graph.compile(checkpointer=checkpointer)
