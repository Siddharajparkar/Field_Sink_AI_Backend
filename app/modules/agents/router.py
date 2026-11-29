"""Agents module routes: customer chat and engineer Copilot. Phase 0: fixed answers and short streams."""
import json
from collections.abc import Iterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.core.contract import guard
from app.core.fixtures import NOW, load

router = APIRouter(tags=["chat", "copilot"])


def sse(events: list[tuple[str, dict]]) -> StreamingResponse:
    """A short, finite event stream in the shape of SseEvent: event name + JSON data."""

    def body() -> Iterator[str]:
        for i, (name, data) in enumerate(events):
            yield f"id: {i}\nevent: {name}\ndata: {json.dumps(data)}\n\n"

    return StreamingResponse(body(), media_type="text/event-stream")


# ---------------- customer chat ----------------
def _thread(id: str = "th-1") -> dict:
    return {"thread_id": id, "ticket_id": None, "language": "en", "created_at": NOW}


def _message(id: str, role: str, text: str, thread_id: str = "th-1") -> dict:
    return {"message_id": id, "thread_id": thread_id, "role": role, "text": text, "text_en": text, "created_at": NOW}


@router.post("/chat/threads", operation_id="createChatThread", status_code=201, dependencies=guard("createChatThread"))
def create_chat_thread(body: dict | None = None):
    return _thread()


@router.get("/chat/threads/{id}", operation_id="getChatThread", dependencies=guard("getChatThread"))
def get_chat_thread(id: str):
    return {**_thread(id), "messages": [_message("m-1", "assistant", "Hello, how can I help?", id)]}


@router.post("/chat/threads/{id}/messages", operation_id="postChatMessage", status_code=202,
             dependencies=guard("postChatMessage"))
def post_chat_message(id: str, body: dict):
    return _message("m-2", "user", body.get("text", ""), id)


@router.get("/chat/threads/{id}/stream", operation_id="streamChatThread", dependencies=guard("streamChatThread"))
def stream_chat_thread(id: str):
    return sse([("token", {"text": "Thanks, "}), ("token", {"text": "I am on it."}),
                ("message", _message("m-3", "assistant", "Thanks, I am on it.", id)), ("done", {})])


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
