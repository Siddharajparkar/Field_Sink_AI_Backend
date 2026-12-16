"""Images module routes: uploads. Thin: read the request, call service.py, shape the answer.

POST /uploads is multipart/form-data: file (required), ticket_id (required), kind, consent.
The body is read through a size cap, so an oversized request is refused while it streams in.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from app.core.contract import contract_roles
from app.core.deps import get_engine
from app.core.security import Claims
from app.modules.images.access import Viewer
from app.modules.images.service import ImagesService, UploadError, get_images_service, read_capped
from app.modules.tickets import service as tickets

router = APIRouter(tags=["uploads"])

FORM_OVERHEAD_BYTES = 64 * 1024  # multipart boundaries and the small text fields

# Roles come from C1 (x-roles); these return the caller's token claims.
CAN_CREATE = Depends(contract_roles("createUpload"))
CAN_GET = Depends(contract_roles("getUpload"))
CAN_LINK = Depends(contract_roles("getUploadLink"))
SERVICE = Depends(get_images_service)


def _viewer(claims: Claims) -> Viewer:
    return Viewer(user_id=claims.sub, role=claims.role)


def _http(exc: UploadError) -> HTTPException:
    return HTTPException(exc.status, exc.message)


def _capped_request(request: Request, max_body: int) -> Request:
    """Same request, but its body stream stops with 413 after max_body bytes (also without Content-Length)."""
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > max_body:
        raise HTTPException(413, "Request is too large")
    seen = 0
    receive = request.receive

    async def capped_receive():
        nonlocal seen
        message = await receive()
        if message["type"] == "http.request":
            seen += len(message.get("body", b""))
            if seen > max_body:
                raise HTTPException(413, "Request is too large")
        return message

    return Request(request.scope, capped_receive)


def _text(form, name: str) -> str | None:
    value = form.get(name)
    if value is None or isinstance(value, UploadFile):
        return None
    return value.strip() or None


def _consent(raw: str | None) -> bool | None:
    if raw is None:
        return None
    if raw.lower() in ("true", "1", "yes"):
        return True
    if raw.lower() in ("false", "0", "no"):
        return False
    raise HTTPException(422, "consent must be true or false")


@router.post("/uploads", operation_id="createUpload", status_code=201)
async def create_upload(request: Request, claims: Claims = CAN_CREATE,
                        service: ImagesService = SERVICE):
    viewer = _viewer(claims)
    max_bytes = service.limits().max_bytes
    content_type = request.headers.get("content-type", "")
    if not content_type.startswith("multipart/form-data"):
        raise HTTPException(415, "Send the image as multipart/form-data")
    form = await _capped_request(request, max_bytes + FORM_OVERHEAD_BYTES).form(max_files=1, max_fields=10)
    try:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise HTTPException(422, "file is required")
        ticket_id = _text(form, "ticket_id")
        if ticket_id is None:
            raise HTTPException(422, "ticket_id is required")
        kind = _text(form, "kind")
        try:
            service.kind_for(viewer, kind)  # cheap checks first, before reading the file
            await run_in_threadpool(service.check_ticket, viewer, ticket_id)
            data = await read_capped(file, max_bytes)
            record = await run_in_threadpool(
                service.create_upload, viewer, ticket_id=ticket_id, data=data, filename=file.filename,
                kind=kind, consent=_consent(_text(form, "consent")))
        except UploadError as exc:
            raise _http(exc) from exc
    finally:
        await form.close()
    if engine := get_engine():  # so that everyone on the ticket sees the photo in its history
        tickets.add_event(engine, ticket_id, "photo.added", {"upload_id": record.upload_id, "kind": record.kind})
    return record.view()


@router.get("/uploads/{id}", operation_id="getUpload")
def get_upload(id: str, claims: Claims = CAN_GET,
               service: ImagesService = SERVICE):
    try:
        return service.get_upload(_viewer(claims), id).view()
    except UploadError as exc:
        raise _http(exc) from exc


@router.get("/uploads/{id}/link", operation_id="getUploadLink")
def get_upload_link(id: str, claims: Claims = CAN_LINK,
                    service: ImagesService = SERVICE):
    try:
        return service.read_link(_viewer(claims), id)
    except UploadError as exc:
        raise _http(exc) from exc