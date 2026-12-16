"""Customer Intake graph (tasks 311 and 314).

  route_intent -> ticket_status | other_request | identify_asset
  identify_asset -> fill_slots -> classify_severity -> confirm_summary -> create_ticket
  ask_customer stops the run (interrupt) whenever something is missing; the customer's answer resumes it.

Mandatory: the machine, what is wrong, the error code (or "no code shown") and whether anyone could be hurt.
A photo is optional and is added to the ticket afterwards.

build(llm, checkpointer) is the shape every graph has. The chat service also passes the caller. Like in the Copilot fix
path, the caller's rights are fixed when the graph is built and are never part of the saved state. Without a caller the
graph acts for nobody: it finds no machine and creates nothing.

ask_customer and confirm_summary do nothing that matters before interrupt(), because LangGraph runs a node again from
its start when it resumes.
"""
import logging
import re
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app.db.rls import RlsContext
from app.modules.agents.graphs.intake import rules
from app.modules.agents.graphs.intake import understand as u
from app.modules.agents.graphs.intake.tools import TicketTools
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced
from app.modules.mcp.acting_as import ANONYMOUS

log = logging.getLogger(__name__)

SHOWN = 10  # machines or tickets listed in one message
ASK = {
    "description": "What is wrong with the machine? Please describe what you see or hear.",
    "error_code": 'Which error code does the machine show? If there is none, reply "no code".',
    "safety_risk": ("Could anyone be hurt, or has anyone been hurt? For example smoke, sparks, an electric shock or "
                    "a leak. Please answer yes or no."),
    "change": "What should I change? For example the machine, the problem, the error code or the safety answer.",
}
HELP = "I can report a problem with one of your machines, or tell you about your tickets. What would you like to do?"
NO_ASSETS = "I cannot find any machine on your account, so I cannot create a ticket. Please contact your service desk."
CANCELLED = "I have cancelled this report. No ticket was created."
CREATE_FAILED = ('I could not create the ticket just now. Your answers are saved. '
                 'Reply "yes" to try again, or "cancel" to stop.')
SAFETY_FIRST = ("Please keep people away from the machine and do not use it. "
                "If anyone is in danger, call your local emergency number first.")


class IntakeState(BaseState, total=False):
    intent: str
    draft_id: str  # new for every report: the idempotency key of create_ticket
    unread: list[str]  # customer texts fill_slots has not read yet
    asked: str | None  # the slot the last question was about
    question: str | None
    choices: list[str]  # asset ids offered in a numbered list
    asset: dict | None
    description: str | None
    error_code: str | None
    no_code: bool
    fault_id: str | None
    fault_title: str | None
    severity: str | None
    doubted_code: str | None  # a code that is not in the catalogue: asked about once, then accepted as written
    safety_risk: bool | None
    full_outage: bool | None
    suggested_for: str | None
    suggested_severity: str | None
    priority: str | None
    priority_level: str | None
    priority_reasons: list[str]
    decision: str | None  # create | change | cancel
    create_failed: bool


NO_CODE_YET = {"error_code": None, "no_code": False, "fault_id": None, "fault_title": None, "severity": None,
               "doubted_code": None}
NEW_REPORT = {**NO_CODE_YET, "asset": None, "description": None, "safety_risk": None, "full_outage": None,
              "asked": None, "question": None, "choices": [], "suggested_for": None, "suggested_severity": None,
              "priority": None, "priority_level": None, "priority_reasons": [], "decision": None,
              "create_failed": False, "ticket_id": None, "output": None}


# ---------------- texts ----------------
def _asset_line(asset: dict) -> str:
    return f"{asset['model_name']}, serial number {asset['serial_no']}"


def _code_text(state: dict) -> str:
    if not state.get("error_code"):
        return "none shown"
    return f"{state['error_code']} ({state.get('fault_title') or 'not in our list for this model'})"


def summary_for_customer(state: dict) -> str:
    down = state.get("full_outage")
    return "\n".join([
        "Please check the details:",
        f"- Machine: {_asset_line(state['asset'])}",
        f"- Problem: {state['description']}",
        f"- Error code: {_code_text(state)}",
        f"- Safety risk: {'yes' if state['safety_risk'] else 'no'}",
        f"- Completely out of use: {'not mentioned' if down is None else 'yes' if down else 'no'}",
        'Shall I create the ticket? Reply "yes", tell me what to change, or "cancel".'])


def summary_for_ticket(state: dict) -> str:
    parts = [state["description"].rstrip(". ") + ".", f"Error code: {_code_text(state)}.",
             f"Safety risk: {'yes' if state['safety_risk'] else 'no'}."]
    if state.get("full_outage"):
        parts.append("Machine completely out of use.")
    return " ".join(parts)


def describe_tickets(tickets: list[dict]) -> str:
    lines = [f"- {t['ticket_id']}: {t['status'].replace('_', ' ')}. {t.get('summary', '')}".rstrip()
             for t in tickets[:SHOWN]]
    if len(tickets) > SHOWN:
        lines.append(f"... and {len(tickets) - SHOWN} more")
    return "\n".join(lines)


def describe_open(tickets: list[dict]) -> str:
    if not tickets:
        return "You have no open tickets."
    return f"You have {len(tickets)} open ticket{'s' if len(tickets) != 1 else ''}:\n{describe_tickets(tickets)}"


# ---------------- slots ----------------
def missing_slot(state: dict) -> str | None:
    if not state.get("description"):
        return "description"
    if not state.get("error_code") and not state.get("no_code"):
        return "error_code"
    if state.get("safety_risk") is None:
        return "safety_risk"
    return None


def _code_found(fault: dict) -> dict:
    return {**NO_CODE_YET, "error_code": fault["code"], "fault_id": fault["fault_id"],
            "fault_title": fault.get("title"), "severity": fault.get("severity")}


def _doubt(state: dict, code: str) -> dict:
    """Ask once about a code the catalogue does not have. The same code again is what the screen really shows."""
    if state.get("doubted_code") and u.compact(state["doubted_code"]) == u.compact(code):
        return {**state, **NO_CODE_YET, "error_code": code}
    return {**state, "doubted_code": code}


def _read_code(state: dict, text: str, faults: list[dict], asked: bool) -> dict:
    if fault := u.known_code(text, faults):
        return {**state, **_code_found(fault)}
    if code := u.unlisted_code(text, asked=asked):
        return _doubt(state, code)
    if u.NO_CODE.search(text) or (asked and (u.STARTS_NO.match(text) or u.UNSURE.search(text))):
        return {**state, **NO_CODE_YET, "no_code": True}
    return state


def _safety_correction(text: str) -> bool | None:
    """ "safety should be no" -> False. None: it is about safety but not clear, so the question is asked again."""
    value = re.sub(r"^.*?\b(safety|risk)\b\W*(risk|answer|concern)?\W*(is|should be|to)?\W*", "", text, flags=re.IGNORECASE)
    answer = u.safety_answer(value) if value else None
    return u.safety_answer(text) if answer is None else answer


class _Nodes:
    def __init__(self, llm, caller: RlsContext, customers, tools, config):
        self.llm, self.caller, self.customers, self.tools, self.config = llm, caller, customers, tools, config

    # ---- what does the customer want? ----
    def route_intent(self, state):
        text = state.get("input", "")
        return {**NEW_REPORT, "intent": u.intent(self.llm, text), "draft_id": uuid4().hex, "unread": [text]}

    def ticket_status(self, state):
        named = [t for t in self.customers.tickets(self.caller) if u.names_id(state["input"], t["ticket_id"])]
        return {"output": describe_tickets(named) if named else
                describe_open(self.customers.open_tickets(self.caller))}

    def other_request(self, state):
        return {"output": HELP}

    # ---- which machine? ----
    def identify_asset(self, state):
        assets = self.customers.assets(self.caller)
        if not assets:
            return {"output": NO_ASSETS, "question": None}
        text, was_asked = state.get("input", ""), state.get("asked") == "asset"
        offered = [a for a in assets if a["asset_id"] in state.get("choices", [])]
        picked = re.fullmatch(r"\W*(?:number|no\.?|option)?\s*(\d{1,3})\W*", text, re.IGNORECASE)
        if was_asked and picked and 1 <= int(picked.group(1)) <= len(offered):
            return self._asset_is(offered[int(picked.group(1)) - 1])
        named = u.assets_named(text, assets)
        if len(named) == 1:
            return self._asset_is(named[0])
        stranger = not named and (was_asked or u.unknown_identifier(text, assets))
        if len(assets) == 1 and not stranger:
            return self._asset_is(assets[0])
        options = named or assets
        lines = [f"{i}. {_asset_line(a)}" for i, a in enumerate(options[:SHOWN], 1)]
        if len(options) > SHOWN:
            lines.append(f"... and {len(options) - SHOWN} more")
        intro = "I could not find that machine on your account. " if stranger else ""
        question = f"{intro}Which machine is it? Reply with the number or the serial number."
        return {"asked": "asset", "choices": [a["asset_id"] for a in options[:SHOWN]],
                "question": "\n".join([question, *lines])}

    @staticmethod
    def _asset_is(asset):
        return {"asset": asset, "asked": None, "question": None, "choices": []}

    # ---- everything else that is mandatory ----
    def fill_slots(self, state):
        known, texts = {**state, "unread": []}, [t for t in state.get("unread") or [] if t.strip()]
        if texts:
            known = self._read(known, texts)
        slot = missing_slot(known)
        question = ASK.get(slot)
        if slot == "error_code" and known.get("doubted_code"):
            question = (f"I do not know the code {known['doubted_code']} for this model. Please check the screen and "
                        'send the code again, or reply "no code".')
        changed = {k: v for k, v in known.items() if v != state.get(k)}
        return {**changed, "asked": slot, "question": question}

    def _read(self, s, texts):
        asked, text = s.get("asked"), "\n".join(texts)
        faults = self.customers.fault_codes(s["asset"]["model_id"])
        if asked == "description" and u.says_something(text):
            s["description"] = text
        elif not s.get("description"):
            s["description"] = next((t for t in texts if u.describes_problem(t, s["asset"])), None)
        if asked == "safety_risk":
            s["safety_risk"] = u.safety_answer(text)
        elif u.hazard(text):
            s["safety_risk"] = True
        if (down := u.outage(text)) is not None:
            s["full_outage"] = down
        if not s.get("error_code") and not s.get("no_code") and asked != "safety_risk":
            s = _read_code(s, text, faults, asked == "error_code")
        if missing_slot(s) and asked != "safety_risk" and len(text.split()) >= 3:
            s = self._read_with_model(s, text, faults)
        return s

    def _read_with_model(self, s, text, faults):
        seen = u.extract(self.llm, text)
        if not s.get("description") and seen["describes_problem"]:
            s["description"] = text
        if seen["safety_risk"]:
            s["safety_risk"] = True
        if seen["full_outage"] and s.get("full_outage") is None:
            s["full_outage"] = True
        if not s.get("error_code") and not s.get("no_code") and not s.get("doubted_code"):
            if seen["error_code"]:
                fault = u.known_code(seen["error_code"], faults)
                return {**s, **_code_found(fault)} if fault else _doubt(s, seen["error_code"])
            if seen["no_code"]:
                return {**s, "no_code": True}
        return s

    def ask_customer(self, state):
        answer = interrupt({"slot": state["asked"], "text": state["question"]})
        # "2" or a serial number answers the machine question and says nothing else
        only_the_asset = state["asked"] == "asset" and not u.describes_problem(answer)
        return {"input": answer, "unread": [*(state.get("unread") or []), *([] if only_the_asset else [answer])]}

    # ---- priority, confirmation, ticket ----
    def classify_severity(self, state):
        asset, severity, out = state["asset"], state.get("severity"), {}
        if not severity:  # no code, or one the catalogue does not have: the model may point at a likely fault
            key = f"{asset['model_id']}|{state['description']}"
            if state.get("suggested_for") != key:
                fault = u.suggest_fault(self.llm, state["description"], self.customers.fault_codes(asset["model_id"]))
                out = {"suggested_for": key, "suggested_severity": (fault or {}).get("severity")}
            severity = {**state, **out}.get("suggested_severity")
        priority = rules.decide(self.config.require(rules.CONFIG_KEY), severity=severity,
                                safety_risk=state["safety_risk"], full_outage=bool(state.get("full_outage")),
                                response_hours=self.customers.response_hours(asset["asset_id"]))
        return {**out, "priority": priority.name, "priority_level": priority.level,
                "priority_reasons": priority.reasons}

    def confirm_summary(self, state):
        if state.get("create_failed"):
            text = CREATE_FAILED
        else:
            text = summary_for_customer(state)
            if state["safety_risk"]:
                text = f"{SAFETY_FIRST}\n\n{text}"
        answer = interrupt({"slot": "confirm", "text": text})
        decision = "cancel" if u.is_cancel(answer) else "create" if u.YES.match(answer) else "change"
        return {"input": answer, "decision": decision, "create_failed": False}

    def apply_change(self, state):
        """A correction at the summary. What it names is cleared and read again; everything else is kept."""
        text = state["input"]
        if u.BARE_NO.match(text) or u.YES.match(text):
            return {"asked": "change", "question": ASK["change"], "unread": []}
        out = {"asked": None, "question": None, "unread": []}
        others = [a for a in self.customers.assets(self.caller) if a["asset_id"] != state["asset"]["asset_id"]]
        named = u.assets_named(text, others)
        if len(named) == 1:  # another model has other codes, so the code is read again
            return {**out, **self._asset_is(named[0]), **NO_CODE_YET, "unread": [text]}
        faults = self.customers.fault_codes(state["asset"]["model_id"])
        about_code = re.search(r"\bcodes?\b", text, re.IGNORECASE) or u.known_code(text, faults)
        about_safety = re.search(r"\b(safety|safe|danger\w*|hazard\w*|risk|hurt)\b", text, re.IGNORECASE)
        down = u.outage(text)
        if about_code:
            out |= {**NO_CODE_YET, **_read_code({}, text, faults, True)}
        if u.hazard(text):
            out["safety_risk"] = True
        elif about_safety:
            out["safety_risk"] = _safety_correction(text)
        if down is not None:
            out["full_outage"] = down
        if about_code or about_safety or down is not None:
            return out
        if body := re.match(r"^\W*(?:the\s+)?(?:problem|description)\s*(?:is|:|should be)\s*(.+)$", text, re.IGNORECASE | re.DOTALL):
            return {**out, "description": body.group(1).strip()}
        if re.search(r"\b(wrong|other|another|different|change the) (machine|asset|equipment|unit|serial)\b", text, re.IGNORECASE) \
                or re.fullmatch(r"\W*(the )?(machine|asset|equipment|unit|serial number)\W*", text, re.IGNORECASE):
            return {**out, "asset": None, **NO_CODE_YET}
        if re.fullmatch(r"\W*(the )?(problem|description)\W*", text, re.IGNORECASE):
            return {**out, "description": None}
        return {**out, "description": f"{state['description'].rstrip('. ')}. {text}"}

    def create_ticket(self, state):
        try:
            ticket = self.tools.create_ticket(
                asset_id=state["asset"]["asset_id"], summary=summary_for_ticket(state), priority=state["priority"],
                fault_id=state.get("fault_id"), idempotency_key=f"intake-{state['draft_id']}")
        except Exception as exc:  # noqa: BLE001 - the answers stay saved; the customer can try again
            log.error("intake could not create a ticket: %s", type(exc).__name__)
            return {"create_failed": True}
        return {"ticket_id": ticket["ticket_id"], "create_failed": False,
                "output": (f"Your ticket {ticket['ticket_id']} is created with {state['priority']} priority. "
                           "You can add a photo to it if you like. We will tell you here when the job is done, "
                           "so you can review it.")}

    def cancelled(self, state):
        return {"output": CANCELLED}


# ---------------- which node comes next ----------------
def _after_intent(state):
    return {"ticket_status": "ticket_status", "other": "other_request"}.get(state["intent"], "identify_asset")


def _after_asset(state):
    if state.get("asset"):
        return "fill_slots"
    return "ask_customer" if state.get("question") else END


def _after_slots(state):
    return "ask_customer" if state.get("question") else "classify_severity"


def _after_answer(state):
    if u.is_cancel(state["input"]):
        return "cancelled"
    return {"asset": "identify_asset", "change": "apply_change"}.get(state["asked"], "fill_slots")


def _after_confirm(state):
    return {"create": "create_ticket", "cancel": "cancelled"}.get(state["decision"], "apply_change")


def _after_change(state):
    if state.get("question"):
        return "ask_customer"
    return "fill_slots" if state.get("asset") else "identify_asset"


def _after_create(state):
    return "confirm_summary" if state.get("create_failed") else END


NODES = ("route_intent", "ticket_status", "other_request", "identify_asset", "fill_slots", "ask_customer",
         "classify_severity", "confirm_summary", "apply_change", "create_ticket", "cancelled")


def build(llm, checkpointer=None, *, caller: RlsContext | None = None, customers=None, tools=None, config=None):
    from app.core.deps import get_config_service
    from app.modules.customer.service import get_customer_service

    caller = caller or ANONYMOUS
    nodes = _Nodes(metered(llm), caller, customers or get_customer_service(), tools or TicketTools(caller),
                   config or get_config_service())
    graph = StateGraph(IntakeState)

    def add(name):
        run = getattr(nodes, name)

        def step(state):
            path = [] if name == "route_intent" else state.get("path", [])
            return {**run(state), "path": [*path, name]}

        graph.add_node(name, traced(name, step))

    for name in NODES:
        add(name)
    graph.add_edge(START, "route_intent")
    graph.add_conditional_edges("route_intent", _after_intent, ["ticket_status", "other_request", "identify_asset"])
    graph.add_conditional_edges("identify_asset", _after_asset, ["fill_slots", "ask_customer", END])
    graph.add_conditional_edges("fill_slots", _after_slots, ["ask_customer", "classify_severity"])
    graph.add_conditional_edges("ask_customer", _after_answer,
                                ["identify_asset", "fill_slots", "apply_change", "cancelled"])
    graph.add_edge("classify_severity", "confirm_summary")
    graph.add_conditional_edges("confirm_summary", _after_confirm, ["create_ticket", "apply_change", "cancelled"])
    graph.add_conditional_edges("apply_change", _after_change, ["fill_slots", "identify_asset", "ask_customer"])
    graph.add_conditional_edges("create_ticket", _after_create, ["confirm_summary", END])
    for name in ("ticket_status", "other_request", "cancelled"):
        graph.add_edge(name, END)
    return graph.compile(checkpointer=checkpointer)
