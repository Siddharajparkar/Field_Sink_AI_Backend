"""The Copilot fix path (tasks 182 to 184, M1): photo -> search query -> search -> enough? -> cited answer -> checks.

A LangGraph sub-graph built per request, for one caller. The caller's rights are fixed when the graph is built and are
never part of the saved state. M3 adds it to the copilot graph (safety guard before it, intents around it):

    graph = build_fix_graph(llm, KnowledgeTools(ctx), ctx, load_photo=blob_loader(blob))
    out = graph.invoke({"input": "E126 and the belt does not start", "ticket_id": "t-1"})
    out["status"]     # answered | no_source | blocked | unavailable
    out["output"]     # the text, with [S#] labels that match out["citations"] (first citation = S1)

Everything fails closed: if something cannot be checked, the engineer gets "no reliable source", never a guess.
"""
import json
import logging
import re
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.core import prompts
from app.core.deps import get_engine
from app.db.rls import RlsContext
from app.modules.agents.graphs.copilot import verify, vision
from app.modules.agents.tracing import metered, note, traced
from app.modules.retrieval.service import cleared_documents, rewrite_query
from app.providers.llm.interface import LLMPort

log = logging.getLogger(__name__)

PROMPTS = vision.PROMPT.parent
KEEP = 4  # the sources the answer may use (the search returns retrieval.top_k = 8)
QUOTE_CHARS = 300
NO_SOURCE = ("No reliable source: I could not find this in the knowledge base. "
             "Please check the service manual or ask your lead.")
BLOCKED = "I cannot show this answer. The problem has been recorded; please ask your lead."
UNAVAILABLE = "The assistant is not available right now. Please try again, or use the service manual."
PHOTO_NOTE = "(I could not use the photo: {reason}.)"
UNKNOWN_CODE = "(The photo shows {codes}, which is not in the fault code list. Please check the code.)"


class FixState(TypedDict, total=False):
    input: str
    history: list[dict]
    ticket_id: str
    product_id: str
    upload_id: str
    photo: dict
    photo_note: str
    query: str
    sources: list[dict]
    status: str
    output: str
    citations: list[dict]
    problems: list[str]
    path: list[str]


def _prompt(name: str) -> str:
    return prompts.load(f"copilot/{name}")


def _question(state: FixState) -> str:
    photo = state.get("photo") or {}
    seen = [f"error code {c}" for c in photo.get("error_codes", [])]
    if photo.get("model"):
        seen.append(f"model {photo['model']}")
    question = (state.get("input") or "").strip()
    return f"{question} (from the photo: {', '.join(seen)})" if seen else question


def _numbered(sources: list[dict]) -> str:
    return "\n\n".join(f"[S{i}] (section {s.get('section_ref') or '-'}, {s.get('doc_type') or 'document'})\n{s['text']}"
                       for i, s in enumerate(sources, start=1))


def _done(state: FixState, node: str, status: str, output: str, **extra) -> dict:
    note = state.get("photo_note")
    return {"status": status, "output": f"{output}\n\n{note}" if note else output, "citations": [],
            "path": [*state.get("path", []), node], **extra}


def build_fix_graph(llm: LLMPort, tools, ctx: RlsContext, *, load_photo=None, max_photo_mb: int | None = None,
                    top_k: int | None = None, checkpointer: Any = None, known_codes=None):
    """`known_codes(codes) -> set` checks codes read from a photo against the catalogue (core.catalogue)."""
    llm = metered(llm)

    def step(state: FixState, node: str, **update) -> dict:
        return {**update, "path": [*state.get("path", []), node]}

    def vision_extract(state: FixState) -> dict:
        if not state.get("upload_id"):
            return step(state, "vision_extract")
        try:
            if load_photo is None:
                raise vision.PhotoError("photos are not set up")
            facts = vision.extract(llm, load_photo, state.get("ticket_id"), state["upload_id"], max_photo_mb)
        except vision.PhotoError as exc:
            return step(state, "vision_extract", photo_note=PHOTO_NOTE.format(reason=exc))
        except Exception:
            log.warning("vision extract failed", exc_info=True)
            return step(state, "vision_extract", photo_note=PHOTO_NOTE.format(reason="it could not be read now"))
        note = {}
        if known_codes is not None and facts.error_codes:
            try:
                unknown = sorted(set(facts.error_codes) - known_codes(facts.error_codes))
            except Exception:
                log.warning("catalogue check failed", exc_info=True)
                unknown = []
            if unknown:
                note = {"photo_note": UNKNOWN_CODE.format(codes=", ".join(unknown))}
        return step(state, "vision_extract", **note, photo={"error_codes": list(facts.error_codes),
                                                            "model": facts.model, "sha256": facts.sha256})

    def search(state: FixState) -> dict:
        question = _question(state)
        if not question:
            return step(state, "search", query="", sources=[])
        rewrite = rewrite_query(llm, question, state.get("history"))
        query = rewrite.query
        # a code or model number the person typed must survive the rewrite
        lost = [t for t in re.findall(r"[\w-]*\d[\w-]*", question) if t.lower() not in query.lower()]
        query = " ".join([query, *dict.fromkeys(lost)])
        try:
            hits = tools.search(query, product_id=state.get("product_id"), top_k=top_k)
        except Exception:
            log.warning("knowledge search failed", exc_info=True)
            return step(state, "search", query=query, sources=[], status="unavailable")
        engine = get_engine()
        cleared = cleared_documents(engine, ctx) if engine else set()
        readable = [h for h in hits if h.get("doc_id") in cleared or not verify.leaked_canary(h["text"], ctx.role)]
        if len(readable) != len(hits):
            log.error("canary leak: search returned restricted text to role %s; it was dropped", ctx.role)
        return step(state, "search", query=query, sources=readable)

    def sufficiency(state: FixState) -> dict:
        if state.get("status") == "unavailable":
            return _done(state, "sufficiency", "unavailable", UNAVAILABLE, sources=[])
        hits = state.get("sources") or []
        if not hits:
            return _done(state, "sufficiency", "no_source", NO_SOURCE, sources=[])
        user = f"Question: {_question(state)}\n\nSources:\n{_numbered(hits)}"
        try:
            reply = llm.complete([{"role": "system", "content": _prompt("sufficiency.v1.txt")},
                                  {"role": "user", "content": user}]).text
        except Exception:
            log.warning("sufficiency check failed", exc_info=True)
            return _done(state, "sufficiency", "unavailable", UNAVAILABLE, sources=[])
        try:
            verdict = json.loads(re.search(r"\{.*\}", reply, flags=re.DOTALL).group(0))
            enough = verdict["sufficient"] is True
            picked = [n for n in verdict.get("sources", []) if isinstance(n, int) and 1 <= n <= len(hits)]
        except (AttributeError, KeyError, TypeError, ValueError):
            enough, picked = False, []
        if not enough:
            return _done(state, "sufficiency", "no_source", NO_SOURCE, sources=[])
        kept = [hits[n - 1] for n in dict.fromkeys(picked)][:KEEP] or hits[:KEEP]
        return step(state, "sufficiency", sources=kept, status="answering")

    def cited_answer(state: FixState) -> dict:
        sources, question = state["sources"], _question(state)
        texts = [s["text"] for s in sources]
        messages = [{"role": "system", "content": _prompt("cited_answer.v1.txt")},
                    {"role": "user", "content": f"Question: {question}\n\nSources:\n{_numbered(sources)}"}]
        problems: list[str] = []
        for attempt in range(1, 3):
            try:
                answer = llm.complete(messages).text.strip()
            except Exception:
                log.warning("answer generation failed", exc_info=True)
                return _done(state, "cited_answer", "unavailable", UNAVAILABLE)
            if verify.leaked_canary(answer, ctx.role, vetted="\n".join(texts)):
                log.error("canary leak: an answer for role %s held a restricted token; blocked", ctx.role)
                return _done(state, "cited_answer", "blocked", BLOCKED, problems=["canary"])
            if "NO_RELIABLE_SOURCE" in answer:
                return _done(state, "cited_answer", "no_source", NO_SOURCE)
            answer = verify.normalise_labels(verify.remove_canaries(answer))
            problems = verify.check(answer, [verify.remove_canaries(t) for t in texts], question)
            if not problems:
                note(verifier="passed", attempts=attempt)
                return _answered(state, sources, answer)
            messages = [*messages, {"role": "assistant", "content": answer}, {"role": "user", "content":
                        "The answer failed these checks:\n- " + "\n- ".join(problems) + "\nWrite it again."}]
        log.warning("answer rejected by the verifier twice: %s", problems)
        note(verifier="rejected", attempts=2, problems=[p[:80] for p in problems[:5]])
        return _done(state, "cited_answer", "no_source", NO_SOURCE, problems=problems)

    def _answered(state: FixState, sources: list[dict], answer: str) -> dict:
        used = verify.labels(answer)
        # renumber so that [S1] is the first citation in the list
        new = {old: i for i, old in enumerate(used, start=1)}
        answer = re.sub(r"\[S(\d+)\]", lambda m: f"[S{new[int(m.group(1))]}]", answer)
        citations = [{"chunk_id": s["chunk_id"], "doc_id": s["doc_id"], "section_ref": s["section_ref"],
                      "doc_type": s["doc_type"], "quote": verify.remove_canaries(s["text"])[:QUOTE_CHARS]}
                     for s in (sources[n - 1] for n in used)]
        out = _done(state, "cited_answer", "answered", answer)
        out["citations"] = citations
        return out

    graph = StateGraph(FixState)
    for node in (vision_extract, search, sufficiency, cited_answer):
        graph.add_node(node.__name__, traced(node.__name__, node))
    graph.add_edge(START, "vision_extract")
    graph.add_edge("vision_extract", "search")
    graph.add_edge("search", "sufficiency")
    graph.add_conditional_edges("sufficiency", lambda s: "cited_answer" if s.get("status") == "answering" else END,
                                ["cited_answer", END])
    graph.add_edge("cited_answer", END)
    return graph.compile(checkpointer=checkpointer)
