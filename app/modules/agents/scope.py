"""What each assistant may talk about. The engineer's Copilot keeps to the selected ticket and its machine; the customer
assistant to the customer's own equipment and tickets. Records are checked first (another ticket or machine, an error
code the machine does not have), then the model judges the rest. The refusals are one line each, from config."""
import re

from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction
from app.modules.agents import registry
from app.modules.agents.tracing import PostgresAgentTracer, run_graph

_REFERENCE = re.compile(r"\b[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+\b")  # ticket, work order and serial numbers
_TICKET_SHAPE = re.compile(r"^(t-[0-9a-f]{8,}|wo-[0-9a-f]{8,}|tkt-[\d-]+)$", re.IGNORECASE)  # the ids we hand out
_CODE = re.compile(r"\b([A-Za-z]{1,3}-?)(\d{2,5})\b")


def refusal(audience: str, outside: str) -> str:
    lines = get_config_service().require(f"bot.refusals_{audience}")
    return lines.get(outside) or lines["unrelated"]


def _records(engine: Engine, message: str, own_ids: set[str], model_ids: set[str]) -> str | None:
    named = {t.lower() for t in _REFERENCE.findall(message)} - own_ids
    with rls_transaction(engine, RlsContext.system()) as conn:
        if named and (any(_TICKET_SHAPE.match(n) for n in named) or conn.execute(text(
                "SELECT 1 FROM svc.tickets WHERE lower(ticket_id) = ANY(:n) UNION ALL "
                "SELECT 1 FROM svc.work_orders WHERE lower(wo_id) = ANY(:n) UNION ALL "
                "SELECT 1 FROM svc.assets WHERE lower(serial_no) = ANY(:n) LIMIT 1"), {"n": list(named)}).first()):
            return "other_ticket"
        models = conn.execute(text("SELECT model_id, name FROM svc.product_models")).all()
        codes = conn.execute(text("SELECT model_id, upper(code) AS code FROM svc.fault_codes")).all()
    said = message.lower()
    mine = [m.name.lower() for m in models if m.model_id in model_ids]
    for other in models:
        name = (other.name or "").lower()
        if other.model_id not in model_ids and name and name in said and not any(name in own for own in mine):
            return "other_product"
    prefixes = {m.group(1).upper() for c in codes if (m := _CODE.fullmatch(c.code))}  # what an error code looks like here
    known = {c.code for c in codes if c.model_id in model_ids}
    for prefix, number in _CODE.findall(message):
        code = f"{prefix}{number}".upper()
        if model_ids and prefix.upper() in prefixes and code not in known:
            return "unknown_code"
    return None


def _judged(engine: Engine, ask: dict, ticket_id: str | None) -> str | None:
    model = get_config_service().get("agents.scope_model") or None
    state = run_graph(registry.get_graph("scope", model=model), "scope", {"ask": ask, "ticket_id": ticket_id},
                      tracer=PostgresAgentTracer(engine))
    return state.get("outside")


def engineer(engine: Engine, message: str, job: dict, history: list[dict]) -> str | None:
    """Why the Copilot must not answer, or None."""
    own = {str(job.get(k) or "").lower() for k in ("ticket_id", "wo_id", "serial_no")}
    found = _records(engine, message, own, {job["model_id"]} if job.get("model_id") else set())
    return found or _judged(engine, {
        "audience": "engineer", "machines": [job.get("model_name")] if job.get("model_name") else [],
        "job": {k: job.get(k) for k in ("ticket_id", "summary")} if job else None,
        "earlier": [m["content"][:200] for m in history[-4:]], "message": message}, job.get("ticket_id"))


def customer(engine: Engine, message: str, assets: list[dict], ticket_ids: list[str], history: list[str],
             ticket_id: str | None) -> str | None:
    """Why the customer assistant must not answer a question, or None."""
    own = {i.lower() for i in ticket_ids} | {str(a.get("serial_no") or "").lower() for a in assets}
    found = _records(engine, message, own, {a["model_id"] for a in assets if a.get("model_id")})
    return found or _judged(engine, {
        "audience": "customer", "machines": sorted({a.get("model_name") or "equipment" for a in assets}), "job": None,
        "earlier": [m[:200] for m in history[-4:]], "message": message}, ticket_id)
