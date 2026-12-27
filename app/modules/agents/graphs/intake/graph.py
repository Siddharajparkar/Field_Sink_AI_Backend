"""Customer Intake graph (tasks 311, 313, 314): understand the conversation, then decide what to say or do.

The graph is pure: it gets the conversation, the customer's assets and their tickets in its state and returns a
reply and, when the customer has confirmed, the action "create_ticket". The chat service does the writing through
the Tool Gateway, so no node touches the database. It runs once per customer message and rebuilds what it knows
from the conversation, so there is nothing to resume after a restart.
"""
import json

from langgraph.graph import END, START, StateGraph

from app.core import prompts
from app.modules.agents.graphs.intake import rules
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = "intake/extract.md"
CONFIRM_MARK = "Reply yes to raise this ticket"
RESTART_MARK = "Tell me what should change"
CLOSED = ("closed", "cancelled")
SHOWN = 50  # machines listed when the customer must pick one (all of them, in practice)


class IntakeState(BaseState, total=False):
    messages: list[dict]  # {"role", "text"} oldest first, the new customer message last
    assets: list[dict]  # the customer's own assets
    tickets: list[dict]  # the customer's tickets
    faults: list[dict]  # the fault catalogue of the customer's models: fault_id, model_id, code, title, severity
    thread_ticket_id: str | None
    slots: dict
    action: dict | None
    ask: str | None  # what the reply asks the customer for ("equipment"), so the screen can show the choices


def _model_view(text: str) -> dict:
    """The model's JSON, or nothing if it did not answer with JSON."""
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start:end + 1]) if 0 <= start < end else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _status_line(ticket: dict) -> str:
    line = f"Ticket {ticket['ticket_id']} is {ticket['status'].replace('_', ' ')}: {ticket['summary']}"
    waiting = rules.waiting_for(ticket)
    return f"{line}. {waiting}" if waiting else line


def _status_reply(latest: str, open_ones: list[dict], tickets: list[dict]) -> str:
    """One ticket when they name it, otherwise their open ones (H-4). Never another customer's: the list given to
    the graph is already only theirs."""
    named = [t for t in tickets if t["ticket_id"].lower() in latest.lower()]
    if named:
        return _status_line(named[0])
    if not open_ones:
        return "You have no open tickets. If something is wrong, tell me what and with which equipment."
    shown = "\n".join(_status_line(t) for t in open_ones[:5])
    return shown + ("\nAnd more: see My tickets." if len(open_ones) > 5 else "")


def _asset_name(asset: dict) -> str:
    return f"{asset.get('model_name') or 'equipment'} (serial {asset['serial_no']})"


def build(llm, checkpointer=None):
    llm = metered(llm)

    def understand(state: IntakeState) -> IntakeState:
        messages = state.get("messages") or [{"role": "user", "text": state.get("input", "")}]
        since = max((i + 1 for i, m in enumerate(messages)
                     if m["role"] == "assistant" and RESTART_MARK in m["text"]), default=0)
        answered, positions = rules.answers(messages[since:])
        faults = state.get("faults") or []
        suggested_reply, suggested, more = rules.suggestion_answer(messages[since:], faults)
        positions |= more
        said = [m["text"] for m in messages[since:] if m["role"] == "user"]
        reports = [m["text"] for i, m in enumerate(messages[since:]) if m["role"] == "user" and i not in positions]
        latest = messages[-1]["text"]
        assets = state.get("assets", [])
        problems = [m for m in reports if rules.is_problem(m, assets)]
        asset = rules.find_asset(said, assets)
        if asset is None and said:  # no serial or number: one machine fits the model and site words (H-3)
            fitting = rules.asset_choices(said, assets)
            asset = fitting[0] if len(fitting) == 1 else None
        slots = {"intent": rules.intent(latest), "problem": " ".join(problems)[:500], "asset": asset}
        if problems:
            try:
                seen = _model_view(llm.complete([
                    {"role": "system", "content": prompts.load(PROMPT)},
                    {"role": "user", "content": slots["problem"]},
                ]).text)
            except Exception:  # noqa: BLE001  no model, or it failed: the rules alone still raise the ticket (H-6)
                seen = {}
            level = rules.highest(rules.severity(slots["problem"]), seen.get("severity"))
            slots["priority"] = rules.highest(level, rules.answer_severity(answered)) if answered else level
            slots["summary"] = str(seen.get("problem") or slots["problem"])[:200]
        slots["answers"] = answered
        # the fault: a code the customer typed, or a suggestion they said yes to (H-2)
        mine = [f for f in faults if slots["asset"] and f.get("model_id") == slots["asset"].get("model_id")]
        slots["fault"] = rules.named_fault(" ".join(said), mine) or (suggested if suggested_reply == "yes" else None)
        slots["suggest"] = (None if slots["fault"] or suggested_reply else rules.likely_fault(slots["problem"], mine))
        if slots["fault"] and problems:  # the catalogue knows how serious this fault is; it may only raise
            slots["priority"] = rules.highest(slots["priority"], (slots["fault"].get("severity") or "").lower())
        slots["spoke"] = any(rules.intent(m) == "report" for m in reports)  # more than a greeting, even if no fault is named
        slots["told"] = " ".join(said)
        previous = next((m["text"] for m in reversed(messages[:-1]) if m["role"] == "assistant"), "")
        slots["awaiting_confirmation"] = CONFIRM_MARK in previous
        return {"slots": slots, "path": [*state.get("path", []), "understand"]}

    def decide(state: IntakeState) -> IntakeState:
        slots, tickets, assets = state["slots"], state.get("tickets", []), state.get("assets", [])
        own = next((t for t in tickets if t["ticket_id"] == state.get("thread_ticket_id")), None)
        action = None
        ask = None
        asset, intent = slots["asset"], slots["intent"]
        open_ones = [t for t in tickets if t["status"] not in CLOSED]
        fault_now = (slots.get("fault") or {}).get("fault_id")
        same_asset = next((t for t in open_ones if asset and t["asset_id"] == asset["asset_id"]
                           and (not fault_now or not t.get("fault_id") or t["fault_id"] == fault_now)), None)

        if intent == "hidden_instructions":
            reply = rules.HIDDEN_REPLY
        elif intent == "person":
            action = {"type": "call_person"}
            reply = rules.PERSON_REPLY
        elif intent == "abuse":
            reply = rules.ABUSE_REPLY
        elif intent == "off_topic" and not slots["problem"]:
            reply = rules.OFF_TOPIC_REPLY
        elif own:
            reply = _status_line(own) + " For a different problem please start a new chat."
        elif intent == "status":
            reply = _status_reply(state["messages"][-1]["text"] if state.get("messages") else "", open_ones,
                                  tickets)
        elif not assets:
            reply = "I cannot find equipment registered to your account. Please contact your service desk."
        elif slots["awaiting_confirmation"] and intent == "no":
            reply = f"No problem, nothing was raised. {RESTART_MARK}."
        elif not slots["problem"] and slots.get("spoke"):
            on = f" with your {_asset_name(asset)}" if asset else ""
            reply = (f"Thanks. What is the problem{on}? For example an error code or message, "
                     "a noise or smell, or what it does not do.")
        elif not slots["problem"]:
            reply = "Hello. What is wrong, and with which equipment?"
            ask = None if asset else "equipment"
        elif not asset:
            ask = "equipment"
            shown = rules.asset_choices([slots["told"]], assets)  # only the ones their words point at (H-3)
            choices = "\n".join(f"{assets.index(a) + 1}. {_asset_name(a)}" for a in shown[:SHOWN])
            reply = f"Which equipment is it? Reply with the number or the serial number:\n{choices}"
        elif same_asset:
            action = {"type": "link_ticket", "ticket_id": same_asset["ticket_id"]}
            reply = f"There is already an open ticket for this equipment. {_status_line(same_asset)}"
        elif slots["awaiting_confirmation"] and intent == "yes":
            action = {"type": "create_ticket", "asset_id": asset["asset_id"], "summary": slots["summary"],
                      "priority": slots["priority"], "description": rules.description(slots["answers"])}
            if slots["fault"]:
                action["fault_id"] = slots["fault"]["fault_id"]
            reply = ""  # the chat service writes it once the ticket exists
        elif slots["suggest"]:
            reply = rules.suggestion_question(slots["suggest"])
        elif question := rules.next_question(slots["answers"], slots["told"], fault_known=bool(slots["fault"])):
            reply = question
        else:
            details = rules.description(slots["answers"])
            fault = slots["fault"]
            reply = (f"Please confirm:\nEquipment: {_asset_name(asset)}\nProblem: {slots['summary']}\n"
                     + (f"Fault: {fault['code']} {fault.get('title') or ''}\n" if fault else "")
                     + (f"{details}\n" if details else "")
                     + f"Priority: {slots['priority']}\n{CONFIRM_MARK}, or no to change it.")
        if slots.get("priority") == "critical" and not own:
            reply = f"{rules.SAFETY_NOTE}\n\n{reply}".strip()
        return {"output": reply, "action": action, "ask": ask, "path": [*state.get("path", []), "decide"]}

    graph = StateGraph(IntakeState)
    previous = START
    for name, node in (("understand", understand), ("decide", decide)):
        graph.add_node(name, traced(name, node))
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    return graph.compile(checkpointer=checkpointer)
