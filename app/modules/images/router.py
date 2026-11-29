"""Images module routes: uploads. Phase 0: answers are fixed; Blob and vision arrive from M5."""
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter

from app.core.contract import guard

router = APIRouter(tags=["uploads"])


def _upload(id: str, body: dict | None = None) -> dict:
    body = body or {}
    return {"upload_id": id, "kind": body.get("kind", "customer"), "status": "pending",
            "ticket_id": body.get("ticket_id"), "caption": None}


@router.post("/uploads", operation_id="createUpload", status_code=201, dependencies=guard("createUpload"))
def create_upload(body: dict):
    return _upload("up-1", body)


@router.get("/uploads/{id}", operation_id="getUpload", dependencies=guard("getUpload"))
def get_upload(id: str):
    return _upload(id)


@router.get("/uploads/{id}/link", operation_id="getUploadLink", dependencies=guard("getUploadLink"))
def get_upload_link(id: str):
    expires = (datetime.now(UTC) + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"url": f"fake-blob://uploads/{id}", "expires_at": expires}
