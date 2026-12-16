"""Customer Intake graph (tasks 311, 313, 314): understand the conversation, then decide what to say or do.

The graph is pure: it gets the conversation, the customer's assets and their tickets in its state and returns a
reply and, when the customer has confirmed, the action "create_ticket". The chat service does the writing through
the Tool Gateway, so no node touches the database. It runs once per customer message and rebuilds what it knows
from the conversation, so there is nothing to resume after a restart.
"""
import json
from pathlib import Path

from langgraph.graph import END, START, StateGraph

from app.modules.agents.graphs.intake import rules
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = Path(__file__).resolve().parents[5] / "prompts" / "intake" / "extract.md"
CONFIRM_MARK = "Reply yes to raise this ticket"
RESTART_MARK = "Tell me what should change"
CLOSED = ("closed", "cancelled")


class IntakeState(BaseState, total=False):
    messages: list[dict]  # {"role", "text"} oldest first, the new customer message last
    assets: list[dict]  # the customer's own assets
    tickets: list[dict]  # the customer's tickets
    thread_ticket_id: str | None
    slots: dict
    action: dict | None


def _model_view(text: str) -> dict:
    """The model's JSON, or nothing if it did not answer with JSON."""
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start:end + 1]) if 0 <= start < end else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _status_line(ticket: dict) -> str:
    return f"Ticket {ticket['ticket_id']} is {ticket['status'].replace('_', ' ')}: {ticket['summary']}"


def _asset_name(asset: dict) -> str:
    return f"{asset.get('model_name') or 'equipment'} (serial {asset['serial_no']})"


def build(llm, checkpointer=None):
    llm = metered(llm)

    def understand(state: IntakeState) -> IntakeState:
        messages = state.get("messages") or [{"role": "user", "text": state.get("input", "")}]
        since = max((i + 1 for i, m in enumerate(messages)
                     if m["role"] == "assistant" and RESTART_MARK in m["text"]), default=0)
        answered, positions = rules.answers(messages[since:])
        said = [m["text"] for m in messages[since:] if m["role"] == "user"]
        reports = [m["text"] for i, m in enumerate(messages[since:]) if m["role"] == "user" and i not in positions]
        latest = messages[-1]["text"]
        assets = state.get("assets", [])
        problems = [m for m in reports if rules.is_problem(m, assets)]
        slots = {"intent": rules.intent(latest), "problem": " ".join(problems)[:500],
                 "asset": rules.find_asset(said, assets)}
        if problems:
            seen = _model_view(llm.complete([
                {"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
                {"role": "user", "content": slots["problem"]},
            ]).text)
            level = rules.highest(rules.severity(slots["problem"]), seen.get("severity"))
            slots["priority"] = rules.highest(level, rules.answer_severity(answered)) if answered else level
            slots["summary"] = str(seen.get("problem") or slots["problem"])[:200]
        slots["answers"] = answered
        slots["told"] = " ".join(said)
        previous = next((m["text"] for m in reversed(messages[:-1]) if m["role"] == "assistant"), "")
        slots["awaiting_confirmation"] = CONFIRM_MARK in previous
        return {"slots": slots, "path": [*state.get("path", []), "understand"]}

    def decide(state: IntakeState) -> IntakeState:
        slots, tickets, assets = state["slots"], state.get("tickets", []), state.get("assets", [])
        own = next((t for t in tickets if t["ticket_id"] == state.get("thread_ticket_id")), None)
        action = None
        asset, intent = slots["asset"], slots["intent"]
        open_ones = [t for t in tickets if t["status"] not in CLOSED]
        same_asset = next((t for t in open_ones if asset and t["asset_id"] == asset["asset_id"]), None)

        if own:
            reply = _status_line(own) + ". For a different problem please start a new chat."
        elif intent == "status":
            reply = "\n".join(_status_line(t) for t in open_ones[:5]) or "You have no open tickets."
        elif not assets:
            reply = "I cannot find equipment registered to your account. Please contact your service desk."
        elif slots["awaiting_confirmation"] and intent == "no":
            reply = f"No problem, nothing was raised. {RESTART_MARK}."
        elif not slots["problem"]:
            reply = "Hello. What is wrong, and with which equipment?"
        elif not asset:
            choices = "\n".join(f"{i}. {_asset_name(a)}" for i, a in enumerate(assets[:10], 1))
            reply = f"Which equipment is it? Reply with the number or the serial number:\n{choices}"
        elif same_asset:
            action = {"type": "link_ticket", "ticket_id": same_asset["ticket_id"]}
            reply = f"There is already an open ticket for this equipment. {_status_line(same_asset)}."
        elif slots["awaiting_confirmation"] and intent == "yes":
            action = {"type": "create_ticket", "asset_id": asset["asset_id"], "summary": slots["summary"],
                      "priority": slots["priority"], "description": rules.description(slots["answers"])}
            reply = ""  # the chat service writes it once the ticket exists
        elif question := rules.next_question(slots["answers"], slots["told"]):
            reply = question
        else:
            details = rules.description(slots["answers"])
            reply = (f"Please confirm:\nEquipment: {_asset_name(asset)}\nProblem: {slots['summary']}\n"
                     + (f"{details}\n" if details else "")
                     + f"Priority: {slots['priority']}\n{CONFIRM_MARK}, or no to change it.")
        if slots.get("priority") == "critical" and not own:
            reply = f"{rules.SAFETY_NOTE}\n\n{reply}".strip()
        return {"output": reply, "action": action, "path": [*state.get("path", []), "decide"]}

    graph = StateGraph(IntakeState)
    previous = START
    for name, node in (("understand", understand), ("decide", decide)):
        graph.add_node(name, traced(name, node))
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    return graph.compile(checkpointer=checkpointer)
