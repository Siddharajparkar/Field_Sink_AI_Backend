"""Assist graph: a customer asks something and gets a plain-words answer.

The graph is pure. It sees only what the chat service gives it: this customer's equipment and tickets, and the
manual excerpts the search found for them. Rules for what may be said are in the prompt (prompts/assist/answer.md).
"""
from langgraph.graph import END, START, StateGraph

from app.core import prompts
from app.core.deps import get_config_service
from app.modules.agents.graphs.intake import rules
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = "assist/answer.md"
RAISE = "RAISE_TICKET"  # the model's way of saying "this is a fault report, not a question"
EXCERPT = 700  # characters of one manual excerpt


class AssistState(BaseState, total=False):
    messages: list[dict]  # {"role", "text"} oldest first, the new customer message last
    assets: list[dict]
    tickets: list[dict]
    passages: list[dict]  # {"title", "text"}
    action: dict | None


def context_text(assets: list[dict], tickets: list[dict], passages: list[dict]) -> str:
    equipment = "\n".join(f"- {a.get('model_name') or 'equipment'}, serial {a['serial_no']}, at {a.get('address') or 'their site'}"
                          for a in assets) or "- none registered"
    own = "\n".join(f"- {t['ticket_id']}: {t['status'].replace('_', ' ')}. {t['summary']}. {rules.waiting_for(t)}".strip()
                    for t in tickets[:10]) or "- none"
    manuals = "\n".join(f"- {p.get('title') or 'manual'}: {p['text'][:EXCERPT].strip()}" for p in passages) or "- none found"
    return f"THEIR EQUIPMENT:\n{equipment}\nTHEIR TICKETS:\n{own}\nPUBLIC MANUAL EXCERPTS:\n{manuals}"


def build(llm, checkpointer=None, *, model: str | None = None):
    llm = metered(llm)

    def answer(state: AssistState) -> AssistState:
        context = context_text(state.get("assets", []), state.get("tickets", []), state.get("passages", []))
        history = [{"role": "assistant" if m["role"] == "assistant" else "user", "content": m["text"]}
                   for m in (state.get("messages") or [])[-int(get_config_service().require("assist.history_messages")):]]
        reply = llm.complete([{"role": "system", "content": f"{prompts.load(PROMPT)}\n\nCONTEXT\n{context}"}, *history],
                             model=model).text.strip()
        action = {"type": "raise_ticket"} if reply == RAISE else None
        return {"output": "" if action else reply, "action": action, "path": [*state.get("path", []), "answer"]}

    graph = StateGraph(AssistState)
    graph.add_node("answer", traced("answer", answer))
    graph.add_edge(START, "answer")
    graph.add_edge("answer", END)
    return graph.compile(checkpointer=checkpointer)
