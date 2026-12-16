"""Agents module routes: customer chat (the Intake graph) and engineer Copilot (Phase 0: fixed answers)."""
import json
from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.contract import contract_roles, guard
from app.core.fixtures import NOW, load
from app.core.security import Claims
from app.db.rls import RlsContext
from app.modules.customer.chat_service import ChatService, get_chat_service

router = APIRouter(tags=["chat", "copilot"])


def sse(events: list[tuple[str, dict]]) -> StreamingResponse:
    """A short, finite event stream in the shape of SseEvent: event name + JSON data."""

    def body() -> Iterator[str]:
        for i, (name, data) in enumerate(events):
            yield f"id: {i}\nevent: {name}\ndata: {json.dumps(data)}\n\n"

    return StreamingResponse(body(), media_type="text/event-stream")


# ---------------- customer chat ----------------
class ChatMessageCreate(BaseModel):
    text: str = Field(min_length=1, max_length=4000, pattern=r"\S")


CHAT = Depends(get_chat_service)
CREATE_THREAD = contract_roles("createChatThread")
GET_THREAD = contract_roles("getChatThread")
POST_MESSAGE = contract_roles("postChatMessage")
STREAM_THREAD = contract_roles("streamChatThread")


def _found(value, thread_id: str):
    """Somebody else's thread answers 404, the same as a thread that does not exist."""
    if value is None:
        raise HTTPException(404, f"Chat thread not found: {thread_id}")
    return value


@router.post("/chat/threads", operation_id="createChatThread", status_code=201)
def create_chat_thread(body: dict | None = None, claims: Claims = Depends(CREATE_THREAD), chat: ChatService = CHAT):
    return chat.create_thread(RlsContext.from_claims(claims))


@router.get("/chat/threads/{id}", operation_id="getChatThread")
def get_chat_thread(id: str, claims: Claims = Depends(GET_THREAD), chat: ChatService = CHAT):
    return _found(chat.thread(RlsContext.from_claims(claims), id), id)


@router.post("/chat/threads/{id}/messages", operation_id="postChatMessage", status_code=202)
def post_chat_message(id: str, body: ChatMessageCreate, claims: Claims = Depends(POST_MESSAGE),
                      chat: ChatService = CHAT):
    return _found(chat.post(RlsContext.from_claims(claims), id, body.text), id)


@router.get("/chat/threads/{id}/stream", operation_id="streamChatThread")
def stream_chat_thread(id: str, claims: Claims = Depends(STREAM_THREAD), chat: ChatService = CHAT):
    """The answer to the last message. Safe to open again: it only reads, it never runs the graph."""
    events = []
    for message in _found(chat.latest_answers(RlsContext.from_claims(claims), id), id):
        events += [("token", {"text": line}) for line in message["text"].splitlines(keepends=True)]
        events.append(("message", message))
    return sse([*events, ("done", {})])


# ---------------- copilot ----------------
@router.post("/copilot/sessions", operation_id="createCopilotSession", status_code=201,
             dependencies=guard("createCopilotSession"))
def create_copilot_session(body: dict | None = None):
    return {"session_id": "cs-1", "wo_id": (body or {}).get("wo_id"), "created_at": NOW}


def _copilot_message(session_id: str) -> dict:
    chunk = load("kb_chunks")[0]
    citation = {"chunk_id": chunk["chunk_id"], "doc_id": chunk["doc_id"], "section_ref": chunk["section_ref"],
                "doc_type": chunk["doc_type"], "title": chunk["title"], "quote": chunk["text"]}
    return {"message_id": "cm-1", "session_id": session_id, "role": "assistant",
            "text": "Switch off power, then clean the condenser coil.", "citations": [citation],
            "safety_verbatim": False}


@router.post("/copilot/sessions/{id}/messages", operation_id="postCopilotMessage", status_code=202,
             dependencies=guard("postCopilotMessage"))
def post_copilot_message(id: str, body: dict):
    return {**_copilot_message(id), "role": "user", "text": body.get("text", ""), "citations": []}


@router.get("/copilot/sessions/{id}/stream", operation_id="streamCopilotSession",
            dependencies=guard("streamCopilotSession"))
def stream_copilot_session(id: str):
    message = _copilot_message(id)
    return sse([("token", {"text": message["text"]}), ("citation", message["citations"][0]),
                ("message", message), ("done", {})])
