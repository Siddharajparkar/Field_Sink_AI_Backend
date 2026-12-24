"""Agents module routes: customer chat and engineer Copilot.

With DATABASE_URL the chat runs the Intake graph (chat.py) and the Copilot its own (copilot.py). Without it the
answers are fixed samples.
"""
import json
from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.contract import contract_roles
from app.core.deps import get_engine
from app.core.fixtures import NOW, cursor_param, limit_param, load
from app.core.security import Claims
from app.modules.agents import actions, chat, copilot
from app.modules.tickets import service as tk

router = APIRouter(tags=["chat", "copilot"])


def sse(events: list[tuple[str, dict]]) -> StreamingResponse:
    """A short, finite event stream in the shape of SseEvent: event name + JSON data."""

    def body() -> Iterator[str]:
        for i, (name, data) in enumerate(events):
            yield f"id: {i}\nevent: {name}\ndata: {json.dumps(data)}\n\n"

    return StreamingResponse(body(), media_type="text/event-stream")


# ---------------- customer chat ----------------
CHAT = {op: contract_roles(op) for op in ("createChatThread", "getChatThread", "postChatMessage", "streamChatThread",
                                           "listChatThreads")}


def _thread(id: str = "th-1") -> dict:
    return {"thread_id": id, "ticket_id": None, "language": "en", "created_at": NOW}


def _message(id: str, role: str, text: str, thread_id: str = "th-1") -> dict:
    return {"message_id": id, "thread_id": thread_id, "role": role, "text": text, "text_en": text, "created_at": NOW}


def _found(call):
    try:
        return call()
    except chat.NotFound as exc:
        raise HTTPException(404, str(exc)) from exc


LATEST_CHAT = contract_roles("getLatestChat")


@router.post("/chat/threads", operation_id="createChatThread", status_code=201)
def create_chat_thread(body: dict | None = None, claims: Claims = Depends(CHAT["createChatThread"])):
    if engine := get_engine():
        return chat.create_thread(engine, claims, (body or {}).get("language"))
    return _thread()


@router.get("/chat/threads", operation_id="listChatThreads")
def list_chat_threads(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param),
                      claims: Claims = Depends(CHAT["listChatThreads"])):
    """The customer's chat history. A new chat starts empty; this list is read only when the customer opens history."""
    if engine := get_engine():
        start = int(cursor) if cursor and cursor.isdigit() else 0
        items, more = chat.list_threads(engine, claims, limit, start)
        return {"items": items, "next_cursor": str(start + limit) if more else None}
    return {"items": [], "next_cursor": None}


@router.get("/chat/latest", operation_id="getLatestChat")
def get_latest_chat(claims: Claims = Depends(LATEST_CHAT)):
    if engine := get_engine():
        return {"thread_id": chat.latest_open_thread(engine, claims)}
    return {"thread_id": None}


@router.get("/chat/threads/{id}", operation_id="getChatThread")
def get_chat_thread(id: str, claims: Claims = Depends(CHAT["getChatThread"])):
    if engine := get_engine():
        return _found(lambda: chat.get_thread(engine, claims, id))
    return {**_thread(id), "messages": [_message("m-1", "assistant", "Hello, how can I help?", id)]}


@router.post("/chat/threads/{id}/messages", operation_id="postChatMessage", status_code=202)
def post_chat_message(id: str, body: dict, claims: Claims = Depends(CHAT["postChatMessage"])):
    words = str(body.get("text", "")).strip()
    if engine := get_engine():
        if not words or len(words) > 2000:
            raise HTTPException(422, "Write between 1 and 2000 characters")
        return _found(lambda: chat.post_message(engine, claims, id, words))
    return _message("m-2", "user", words, id)


@router.get("/chat/threads/{id}/stream", operation_id="streamChatThread")
def stream_chat_thread(id: str, claims: Claims = Depends(CHAT["streamChatThread"])):
    """Replays the newest answer as a stream: the answer is already written when the message post returns."""
    if engine := get_engine():
        messages = _found(lambda: chat.get_thread(engine, claims, id))["messages"]
        if not messages or messages[-1]["role"] != "assistant":
            return sse([("done", {})])
        reply = messages[-1]
    else:
        reply = _message("m-3", "assistant", "Thanks, I am on it.", id)
    words = reply["text"].split(" ")
    tokens = [("token", {"text": w + (" " if i < len(words) - 1 else "")}) for i, w in enumerate(words)]
    return sse([*tokens, ("message", reply), ("done", {})])


# ---------------- copilot ----------------
CONFIRM = contract_roles("confirmCopilotAction")


@router.post("/copilot/actions/{id}/confirm", operation_id="confirmCopilotAction")
def confirm_copilot_action(id: str, claims: Claims = Depends(CONFIRM)):
    engine = get_engine()
    if engine is None:
        return {"proposal_id": id, "tool": "open_finish", "label": "Finish the job", "status": "confirmed",
                "wo_id": "wo-1"}
    try:
        return actions.confirm(engine, id, claims.sub, claims.engineer_id or "")
    except tk.NotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except tk.Conflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc

COPILOT = {op: contract_roles(op) for op in ("createCopilotSession", "listCopilotMessages", "postCopilotMessage", "streamCopilotSession")}


def _owned(call):
    try:
        return call()
    except copilot.NotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc


@router.post("/copilot/sessions", operation_id="createCopilotSession", status_code=201)
def create_copilot_session(body: dict | None = None, claims: Claims = Depends(COPILOT["createCopilotSession"])):
    wo_id = (body or {}).get("wo_id")
    if engine := get_engine():
        return _owned(lambda: copilot.create_session(engine, claims, wo_id))
    return {"session_id": "cs-1", "wo_id": wo_id, "created_at": NOW}


def _sample_message(session_id: str) -> dict:
    chunk = load("kb_chunks")[0]
    citation = {"chunk_id": chunk["chunk_id"], "doc_id": chunk["doc_id"], "section_ref": chunk["section_ref"],
                "doc_type": chunk["doc_type"], "title": chunk["title"], "quote": chunk["text"]}
    return {"message_id": "cm-1", "session_id": session_id, "role": "assistant",
            "text": "Switch off power, then clean the condenser coil.", "citations": [citation],
            "safety_verbatim": False}


@router.get("/copilot/sessions/{id}/messages", operation_id="listCopilotMessages")
def list_copilot_messages(id: str, claims: Claims = Depends(COPILOT["listCopilotMessages"])):
    if engine := get_engine():
        return {"items": _owned(lambda: copilot.list_messages(engine, claims, id))}
    return {"items": []}


@router.post("/copilot/sessions/{id}/messages", operation_id="postCopilotMessage", status_code=202)
def post_copilot_message(id: str, body: dict, claims: Claims = Depends(COPILOT["postCopilotMessage"])):
    words = str(body.get("text", "")).strip()
    if engine := get_engine():
        if not words or len(words) > 2000:
            raise HTTPException(422, "Write between 1 and 2000 characters")
        uploads = [str(u) for u in body.get("upload_ids") or []][:4]
        return _owned(lambda: copilot.post_message(engine, claims, id, words, uploads))
    return {**_sample_message(id), "role": "user", "text": words, "citations": []}


@router.get("/copilot/sessions/{id}/stream", operation_id="streamCopilotSession")
def stream_copilot_session(id: str, claims: Claims = Depends(COPILOT["streamCopilotSession"])):
    if engine := get_engine():
        message = _owned(lambda: copilot.last_answer(engine, claims, id))
        if message is None:
            return sse([("done", {})])
    else:
        message = _sample_message(id)
    cites = [("citation", c) for c in message["citations"]]
    return sse([("token", {"text": message["text"]}), *cites, ("message", message), ("done", {})])
