"""Rework graph: writes the brief of a reopened ticket from what the earlier visits left behind.

The graph is pure. The caller gives it the facts from the records (earlier visits, the customer's words, the part
numbers of the machine). The model writes the brief (prompts/rework/brief.md); Python then keeps only what can be
checked: part numbers must be in the machine's catalogue, text is trimmed, anything else is dropped. If the model cannot
be reached or answers in the wrong shape, the brief is built from the records alone: nothing is invented.
"""
import json
import logging
import re

from langgraph.graph import END, START, StateGraph

from app.core import prompts
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = "rework/brief.md"
log = logging.getLogger(__name__)
MAX_CAUSES = 3
MAX_TEXT = 400


class ReworkState(BaseState, total=False):
    facts: dict  # {"earlier": [...], "reported": {...}, "known_parts": [...]}
    max_retries: int
    brief: dict
    source: str  # "model" or "records"


def _text(value, limit: int = MAX_TEXT) -> str:
    return " ".join(str(value or "").split())[:limit]


def read_brief(reply: str, known_parts: set[str]) -> tuple[dict | None, str | None]:
    """(brief, problem). problem is None when the reply can be used."""
    found = re.search(r"\{.*\}", reply or "", flags=re.DOTALL)
    try:
        data = json.loads(found.group(0)) if found else None
    except ValueError:
        data = None
    if not isinstance(data, dict):
        return None, "the reply was not one JSON object"
    causes = [_text(c, 160) for c in (data.get("suspected_causes") or []) if _text(c, 160)][:MAX_CAUSES]
    parts = [p for p in dict.fromkeys(str(p).strip() for p in (data.get("parts_to_check") or [])) if p in known_parts]
    brief = {"what_was_done": _text(data.get("what_was_done")), "still_wrong": _text(data.get("still_wrong")),
             "suspected_causes": causes, "parts_to_check": parts, "advice": _text(data.get("advice"))}
    if not brief["what_was_done"] and not brief["still_wrong"]:
        return None, "the brief says neither what was done nor what is still wrong"
    return brief, None


def from_records(facts: dict) -> dict:
    """The brief when no model answer can be used: only what the records say."""
    earlier = facts.get("earlier") or []
    last = earlier[-1] if earlier else {}
    done = last.get("summary") or last.get("notes") or ""
    return {"what_was_done": _text(done) or "The earlier visit wrote no summary.",
            "still_wrong": _text(last.get("customer_said")), "suspected_causes": [], "parts_to_check": [], "advice": ""}


def build(llm, checkpointer=None, *, model: str | None = None):
    llm = metered(llm)

    def write(state: ReworkState) -> ReworkState:
        facts = state["facts"]
        known = {str(p) for p in facts.get("known_parts") or []}
        messages = [{"role": "system", "content": prompts.load(PROMPT)},
                    {"role": "user", "content": json.dumps(facts, default=str)}]
        problem = "no attempt was made"
        for _ in range(int(state.get("max_retries", 0)) + 1):
            try:
                reply = llm.complete(messages, model=model).text
            except Exception:
                log.warning("the rework model could not be reached", exc_info=True)
                problem = "the rework model could not be reached"
                continue
            brief, problem = read_brief(reply, known)
            if brief is not None:
                return {"brief": brief, "source": "model", "path": [*state.get("path", []), "write"]}
            messages = [*messages, {"role": "assistant", "content": reply},
                        {"role": "user", "content": f"That cannot be used: {problem}. Reply again in the format."}]
        return {"brief": from_records(facts), "source": "records", "path": [*state.get("path", []), "write"]}

    graph = StateGraph(ReworkState)
    graph.add_node("write", traced("write", write))
    graph.add_edge(START, "write")
    graph.add_edge("write", END)
    return graph.compile(checkpointer=checkpointer)
