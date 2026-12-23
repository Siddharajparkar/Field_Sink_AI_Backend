"""Scope graph: may the assistant answer this message at all? One model call that only classifies."""
import json
import logging
import re

from langgraph.graph import END, START, StateGraph

from app.core import prompts
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = "scope/check.md"
OUTSIDE = ("other_ticket", "other_product", "restricted", "unrelated")
log = logging.getLogger(__name__)


class ScopeState(BaseState, total=False):
    ask: dict  # audience, machines, job, earlier, message
    outside: str | None  # one of OUTSIDE; None: answer it


def build(llm, checkpointer=None, *, model: str | None = None):
    llm = metered(llm)

    def check(state: ScopeState) -> ScopeState:
        try:
            reply = llm.complete([{"role": "system", "content": prompts.load(PROMPT)},
                                  {"role": "user", "content": json.dumps(state["ask"], default=str)}],
                                 model=model).text
            found = json.loads(re.search(r"\{.*\}", reply, flags=re.DOTALL).group(0)).get("scope")
        except Exception:
            log.warning("the scope check gave nothing usable", exc_info=True)
            found = None
        return {"outside": found if found in OUTSIDE else None, "path": [*state.get("path", []), "check"]}

    graph = StateGraph(ScopeState)
    graph.add_node("check", traced("check", check))
    graph.add_edge(START, "check")
    graph.add_edge("check", END)
    return graph.compile(checkpointer=checkpointer)
