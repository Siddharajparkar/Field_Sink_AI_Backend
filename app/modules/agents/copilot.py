"""Engineer FIXORA: keeps the conversation, checks both directions for safety and runs the graph."""
import json
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as TooSlow
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.core.ids import sortable_id
from app.core.redaction import redact_contact
from app.core.security import Claims
from app.db.rls import RlsContext, rls_transaction
from app.modules.agents import (
    actions,
    blocks,
    copilot_support,
    facts,
    limits,
    refusals,
    registry,
    scope,
)
from app.modules.agents.graphs.copilot import fix_path
from app.modules.agents.graphs.copilot.graph import NOTHING as NO_SOURCE
from app.modules.agents.graphs.copilot.graph import factual_answer
from app.modules.agents.graphs.copilot.tools import KnowledgeTools
from app.modules.agents.tracing import PostgresAgentTracer, run_graph
from app.modules.retrieval.fastpath import service as fastpath
from app.modules.retrieval.service import log_search, search
from app.providers import registry as providers
from app.providers.embedder.careful import CarefulEmbedder
from app.providers.guard.local import RULES as GUARD_RULES

log = logging.getLogger(__name__)
BLOCKED = "I cannot help with that message. Please ask about the repair."
UNSAFE = "I cannot show that answer. Please ask your service lead."
SLOW = ("The assistant is slow right now, so here are the facts from the job records. "
        "Ask again in a minute for the manuals.")
# a question about how to fix it: only then is a proven fix offered first (tiers 1 and 2)
FIX_QUESTION = re.compile(r"\b(fix|repair|solve|resolve|what (should|do|can) i (do|try|check)|how (do|to|can)|"
                          r"what worked|cause|why)\b", re.IGNORECASE)


class NotFound(LookupError):
    pass


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _message(row) -> dict:
    found = {"message_id": row.message_id, "session_id": row.session_id, "role": row.role, "text": row.text,
             "citations": row.citations or [], "safety_verbatim": row.safety_verbatim}
    if getattr(row, "tier", None):
        found["tier"] = row.tier
    if row.role == "assistant":
        found["blocks"] = blocks.build(row.text, found["citations"], bool(row.safety_verbatim), _follow_ups())
    return found


def _follow_ups() -> list[str]:
    try:
        return [str(q) for q in get_config_service().require("copilot.follow_ups")]
    except Exception:  # a missing setting only means no suggestions are shown
        log.warning("copilot.follow_ups could not be read", exc_info=True)
        return []


def create_session(engine: Engine, claims: Claims, wo_id: str | None) -> dict:
    """The engineer's session for this job. Asked again (another page, another tab, after a sign-in) it returns the
    same session, so the conversation continues instead of starting empty."""
    if wo_id:
        facts.job_facts(engine, wo_id, claims.engineer_id)  # refuses another engineer's job
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        row = None
        if wo_id:
            row = conn.execute(text("SELECT * FROM app.copilot_sessions WHERE user_id = :u AND wo_id = :w "
                                    "ORDER BY created_at DESC, session_id DESC LIMIT 1"),
                               {"u": claims.sub, "w": wo_id}).first()
        if row is None:
            row = conn.execute(text("INSERT INTO app.copilot_sessions (session_id, user_id, wo_id) "
                                    "VALUES (:s, :u, :w) RETURNING *"),
                               {"s": sortable_id("cs"), "u": claims.sub, "w": wo_id}).first()
    return {"session_id": row.session_id, "wo_id": row.wo_id, "created_at": _iso(row.created_at)}


def list_messages(engine: Engine, claims: Claims, session_id: str) -> list[dict]:
    """Everything said in this session, oldest first, so a page that was closed can show the conversation again."""
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        _session(conn, session_id, claims.sub)
        rows = conn.execute(text("SELECT * FROM app.copilot_messages WHERE session_id = :s "
                                 "ORDER BY created_at, message_id"), {"s": session_id}).all()
    return [{**_message(r), **({"actions": actions.for_message(engine, r.message_id)} if r.role == "assistant" else {})}
            for r in rows]


def _session(conn, session_id: str, user_id: str):
    row = conn.execute(text("SELECT * FROM app.copilot_sessions WHERE session_id = :s AND user_id = :u"),
                       {"s": session_id, "u": user_id}).first()
    if row is None:
        raise NotFound(f"FIXORA session not found: {session_id}")
    return row


def _add(conn, session_id: str, role: str, body: str, cites=None, verbatim=False, tier=None) -> dict:
    return _message(conn.execute(text(
        "INSERT INTO app.copilot_messages (message_id, session_id, role, text, citations, safety_verbatim, tier, "
        "created_at) VALUES (:m, :s, :r, :x, CAST(:c AS jsonb), :v, :tier, :at) RETURNING *"),
        {"m": sortable_id("cm"), "s": session_id, "r": role, "x": body, "c": json.dumps(cites or []),
         "v": verbatim, "tier": tier, "at": datetime.now(UTC)}).first())


def last_answer(engine: Engine, claims: Claims, session_id: str) -> dict | None:
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        _session(conn, session_id, claims.sub)
        row = conn.execute(text("SELECT * FROM app.copilot_messages WHERE session_id = :s "
                                "ORDER BY created_at DESC, message_id DESC LIMIT 1"), {"s": session_id}).first()
    if not row or row.role != "assistant":
        return None
    return {**_message(row), "actions": actions.for_message(engine, row.message_id)}


def _sections(engine: Engine, claims: Claims, question: str, embedder, product: str | None = None) -> list[dict]:
    """Passages of the knowledge base this engineer may read; none when it is empty or cannot be searched."""
    try:
        found = search(engine, RlsContext.from_claims(claims), question, embedder, top_k=3, product_hint=product)
    except Exception:  # an answer from the job records is better than no answer
        log.exception("knowledge search failed")
        return []
    kept = []
    for c in found:
        if re.search(GUARD_RULES["prompt attack"], c.text, re.IGNORECASE):
            # a passage that tries to give the assistant orders is never used (K10, C-6)
            log.warning("passage %s looks like hidden instructions; left out", c.chunk_id)
            continue
        kept.append({"chunk_id": c.chunk_id, "doc_id": c.doc_id, "section_ref": c.section_ref,
                     "doc_type": c.doc_type, "title": c.title, "text": redact_contact(c.text)})
    return kept


def _history(conn, session_id: str, keep: int, chars: int = 600) -> list[dict]:
    """The last messages of this conversation, oldest first. Read before the new question is stored."""
    rows = conn.execute(text("SELECT role, text FROM app.copilot_messages WHERE session_id = :s "
                             "ORDER BY created_at DESC, message_id DESC LIMIT :n"), {"s": session_id, "n": keep}).all()
    return [{"role": r.role, "content": r.text[:chars]} for r in reversed(rows)]


def _cited_path(engine: Engine, claims: Claims, question: str, job: dict, history: list[dict]) -> dict:
    """The stricter path for a real model (tasks 183, 184): search, enough sources?, cited answer, checks."""
    ctx = RlsContext.from_claims(claims)
    llm = providers.get_adapter("llm")
    graph = fix_path.build_fix_graph(llm, KnowledgeTools(ctx), ctx)
    return run_graph(graph, "copilot_cited", {"input": question, "history": history, "ticket_id": job.get("ticket_id"),
                                               "product_id": job.get("model_id")}, tracer=PostgresAgentTracer(engine))


def _proven_fix(engine: Engine, claims: Claims, query: str, job: dict, fault: dict | None, embedder) -> dict | None:
    """Tier 1 (same model and fault code), then tier 2 (same meaning), over proven fixes only. The gate is the one
    triage uses: active, not stale, not under caution, not failing more than it works."""
    config = get_config_service()
    if not config.get("flags.fastpath_enabled"):
        return None
    ctx = RlsContext.from_claims(claims)
    fault_id = (fault or {}).get("fault_id") or job.get("fault_id")
    symptoms = f"{job.get('summary') or ''} {job.get('description') or ''} {query}"  # what the customer reported
    started = time.perf_counter()
    hit = fastpath.tier1(engine, ctx, job.get("model_id"), fault_id, symptoms, job.get("asset_id"),
                         float(config.get("learning.fastpath_symptom_overlap")))
    hit = hit or fastpath.tier2(engine, ctx, query, embedder, job.get("model_id"), fault_id,
                                float(config.get("learning.fastpath_gate_threshold")))
    log_search(engine, query, hit.tier if hit else "fast_miss", 1 + len(hit.alternatives) if hit else 0,
               int((time.perf_counter() - started) * 1000))
    if hit is None:
        return None
    case = hit.case
    worked = f" It worked {case.successes} of {case.successes + case.failures} times." if case.successes else ""
    lines = [("A fix that worked before for this model and fault:" if hit.tier == "fast1"
              else "A fix that worked before for a very similar problem:"), case.fix + worked]
    if case.hours:
        lines.append(f"Usual time: {case.hours:g} h.")
    if case.parts:
        lines.append("Parts used: " + ", ".join(case.parts) + ".")
    for other in hit.alternatives:
        lines.append(f"Also worked: {other.fix}")
    lines.append("If it does not work, tell me what you saw and I will look in the manuals.")
    cites = [{**case.citation, "title": "Proven fix", "quote": case.fix[:400]}] if case.citation else []
    return {"answer": "\n".join(lines), "cites": cites, "tier": "tier1" if hit.tier == "fast1" else "tier2"}


def _from_the_manuals(engine: Engine, claims: Claims, asked: str, found: dict, sections: list[dict],
                      real: bool, history: list[dict]) -> dict:
    """Tier 3: the cited path for a real model. When the manuals do not settle it, a real model still answers the
    way a colleague would, from the job facts, the passages and the conversation (and says what it is sure of).
    The stand-in model has no such voice, so it keeps the plain facts and the on-topic check."""
    job = found.get("job") or {}
    procedures = [s for s in sections if s["doc_type"] == "sop"]
    cited = _cited_path(engine, claims, asked, job, history) if real and job else {}
    if cited.get("status") == "answered":
        cites = [{**c, "title": c.get("title") or c["doc_id"]} for c in cited["citations"]]
        answer = cited["output"]
        if procedures:  # the checked answer, under the safety procedure quoted word for word (C-6)
            sop = procedures[0]
            answer = f"Safety procedure ({sop.get('title')}):\n{sop['text']}\n\n{answer}"
            cites = [{**{k: sop[k] for k in ("chunk_id", "doc_id", "section_ref", "doc_type", "title")},
                      "quote": sop["text"][:400]}, *cites]
        return {"answer": answer, "cites": cites, "verbatim": bool(procedures), "tier": "tier3"}
    if job and not real and not copilot_support.on_topic(asked, found):
        return {"answer": NO_SOURCE, "cites": [], "verbatim": False, "tier": "no_answer"}
    state = run_graph(registry.get_graph("copilot"), "copilot", {
        "question": asked, "facts": found, "sections": sections, "history": history,
        "ticket_id": job.get("ticket_id"), "use_model": real}, tracer=PostgresAgentTracer(engine))
    cites = facts.citations(found) + [
        {**{k: s[k] for k in ("chunk_id", "doc_id", "section_ref", "doc_type", "title")}, "quote": s["text"][:400]}
        for s in sections]
    cites = list({x["chunk_id"]: x for x in cites}.values())
    answer = state["output"]
    if answer == NO_SOURCE:
        tier = "no_answer"
    elif sections:
        tier = "tier3"
    else:
        tier = "facts_only"
    return {"answer": answer, "cites": cites, "verbatim": state.get("safety_verbatim", False), "tier": tier}


def _within_time(work, seconds: float):
    """Runs work() but waits at most `seconds`. None when it was slower (it finishes on its own, unused)."""
    pool = ThreadPoolExecutor(max_workers=1)
    job = pool.submit(work)
    try:
        return job.result(timeout=seconds)
    except TooSlow:
        log.warning("the copilot model step took longer than %s s", seconds)
        return None
    except Exception:
        log.exception("the copilot model step failed")
        return None
    finally:
        pool.shutdown(wait=False)


def _facts_only(asked: str, found: dict) -> dict:
    said = factual_answer(asked, found) if found.get("job") else ""
    return {"answer": f"{SLOW}\n\n{said}".strip(), "cites": facts.citations(found), "verbatim": False,
            "tier": "facts_only"}


def post_message(engine: Engine, claims: Claims, session_id: str, question: str,
                 upload_ids: list[str] | None = None) -> dict:
    """Store the engineer's question and the answer. Returns the question.

    The order (K9): proven fix for this model and fault (tier 1), proven fix by meaning (tier 2), the manuals
    (tier 3). The question is embedded once for all of them. The model step has a time limit; when it is slower
    the engineer gets the job facts. The tier that answered is stored with the answer.
    """
    guard = providers.get_adapter("guard")
    config = get_config_service()
    stop = limits.stopped(engine, claims.sub)
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        session = _session(conn, session_id, claims.sub)
        earlier = _history(conn, session_id, int(config.get("copilot.history_messages")),
                           int(config.get("copilot.history_chars")))
        mine = _add(conn, session_id, "user", question)
        if stop:
            _add(conn, session_id, "assistant", stop, tier="no_answer")
            return mine
        checked = guard.check(question, direction="input")
        if not checked.allowed:
            if refusals.is_outage(checked.reasons):
                _add(conn, session_id, "assistant", limits.busy_line(), tier="no_answer")
                return mine
            refusals.tell_lead(claims.sub, "engineer copilot", question, checked.reasons)
            _add(conn, session_id, "assistant", BLOCKED, tier="no_answer")
            return mine
    job_now = facts.job_facts(engine, session.wo_id, claims.engineer_id).get("job") or {}
    if outside := scope.engineer(engine, question, job_now, earlier):  # another ticket or machine, or not this job
        with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
            _add(conn, session_id, "assistant", scope.refusal("engineer", outside), tier="no_answer")
        return mine
    real = not providers.is_fake("llm", providers.selected()["llm"])
    embedder = CarefulEmbedder(providers.get_adapter("embedder"), retries=int(config.get("copilot.embed_retries")))
    codes, note, described = [], "", ""
    if upload_ids:
        codes, note, described = copilot_support.read_photo(engine, providers.get_adapter("llm"), session.wo_id, upload_ids[0])
    asked = f"{question} (from the photo: error code {', '.join(codes)})" if codes else question
    found = facts.job_facts(engine, session.wo_id, claims.engineer_id, asked)
    job = found.get("job") or {}
    query = f"{asked} {job.get('model_name') or ''}".strip()  # the one text that is embedded

    result = None
    if job and FIX_QUESTION.search(asked):
        try:
            result = _proven_fix(engine, claims, query, job, found.get("fault"), embedder)
        except Exception:  # the manuals are still there
            log.exception("proven fix lookup failed")
    if result:
        result["verbatim"] = False
    else:
        sections = _sections(engine, claims, query, embedder, job.get("model_id"))
        result = _within_time(lambda: _from_the_manuals(engine, claims, asked, found, sections, real, earlier),
                              float(config.get("copilot.time_limit_seconds")))
        result = result or _facts_only(asked, found)
    answer, cites, verbatim, tier = result["answer"], result["cites"], result["verbatim"], result["tier"]
    tried = {t["case_id"] for t in (found.get("advice") or {}).get("already_tried", [])}
    for case in copilot_support.similar_by_photo(engine, RlsContext.from_claims(claims), described,
                                                 job.get("model_id"), tried):
        answer = f"{answer}\n\nA similar photo was seen before. What was done: {case['fix']}"
        cites.append({"chunk_id": case["chunk_id"], "doc_id": f"img-{case['case_id']}", "section_ref": "photo",
                      "doc_type": "image_case", "title": "Earlier photo case", "quote": case["description"][:400]})
    if note:
        answer = f"{answer}\n\n{note}"
    if not guard.check(answer, direction="output").allowed:
        answer, cites, verbatim, tier = UNSAFE, [], False, "no_answer"
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        reply = _add(conn, session_id, "assistant", answer, cites, verbatim, tier)
    if job and answer not in (BLOCKED, UNSAFE):
        actions.propose(engine, reply["message_id"], claims.sub, job)
    return mine
