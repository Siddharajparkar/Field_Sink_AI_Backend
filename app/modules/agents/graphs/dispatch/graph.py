"""Dispatch graph: the model chooses which eligible engineer gets a job, and says why.

The graph is pure. The caller gives it the job and the eligible engineers (certified, with a free slot, not already
tried); who is eligible is decided from records, who gets the job is decided here by the model (prompts/dispatch/
choose.md). An answer that names nobody on the list is sent back to the model; if it still cannot choose, the job
goes to the lead.
"""
import json
import logging
import re

from langgraph.graph import END, START, StateGraph

from app.core import prompts
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = "dispatch/choose.md"
log = logging.getLogger(__name__)


class DispatchState(BaseState, total=False):
    job: dict
    candidates: list[dict]  # {"engineer_id", "free_from", "distance_km", "open_jobs", "same_fault_jobs", ...}
    max_retries: int
    engineer_id: str | None  # None: the job goes to the lead
    why: str


def read_choice(reply: str, allowed: set[str]) -> tuple[str | None, str, str | None]:
    """(engineer_id, why, problem). problem is None when the reply can be used."""
    found = re.search(r"\{.*\}", reply, flags=re.DOTALL)
    try:
        data = json.loads(found.group(0)) if found else None
    except ValueError:
        data = None
    if not isinstance(data, dict):
        return None, "", "the reply was not one JSON object"
    why = str(data.get("why") or "").strip()[:500]
    if data.get("send_to_lead") is True:
        return None, why or "the assignment model asked for a person", None
    chosen = data.get("engineer_id")
    if chosen not in allowed:
        return None, why, f"{chosen!r} is not one of the candidates"
    return chosen, why or "chosen by the assignment model", None


def build(llm, checkpointer=None, *, model: str | None = None):
    llm = metered(llm)

    def choose(state: DispatchState) -> DispatchState:
        allowed = {c["engineer_id"] for c in state["candidates"]}
        messages = [{"role": "system", "content": prompts.load(PROMPT)},
                    {"role": "user", "content": json.dumps({"job": state["job"], "candidates": state["candidates"]},
                                                           default=str)}]
        problem = "no attempt was made"
        for _ in range(int(state.get("max_retries", 0)) + 1):
            try:
                reply = llm.complete(messages, model=model).text
            except Exception:
                log.warning("the assignment model could not be reached", exc_info=True)
                problem = "the assignment model could not be reached"
                continue
            chosen, why, problem = read_choice(reply, allowed)
            if problem is None:
                return {"engineer_id": chosen, "why": why, "path": [*state.get("path", []), "choose"]}
            messages = [*messages, {"role": "assistant", "content": reply},
                        {"role": "user", "content": f"That cannot be used: {problem}. Reply again in the format."}]
        return {"engineer_id": None, "why": f"no engineer was chosen: {problem}",
                "path": [*state.get("path", []), "choose"]}

    graph = StateGraph(DispatchState)
    graph.add_node("choose", traced("choose", choose))
    graph.add_edge(START, "choose")
    graph.add_edge("choose", END)
    return graph.compile(checkpointer=checkpointer)
