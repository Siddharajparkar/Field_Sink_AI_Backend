"""Images module routes: uploads. Thin: read the request, call service.py, shape the answer.

POST /uploads is multipart/form-data: file (required), ticket_id (required), kind, consent.
The body is read through a size cap, so an oversized request is refused while it streams in.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from app.core.contract import contract_roles
from app.core.deps import get_config_service, get_engine
from app.core.security import Claims
from app.db.rls import RlsContext, rls_transaction
from app.jobs.runner import enqueue
from app.modules.images import checks
from app.modules.images.access import Viewer
from app.modules.images.service import ImagesService, UploadError, get_images_service, read_capped
from app.modules.tickets import service as tickets

router = APIRouter(tags=["uploads"])

FORM_OVERHEAD_BYTES = 64 * 1024  # multipart boundaries and the small text fields

# Roles come from C1 (x-roles); these return the caller's token claims.
CAN_CREATE = Depends(contract_roles("createUpload"))
CAN_GET = Depends(contract_roles("getUpload"))
CAN_LINK = Depends(contract_roles("getUploadLink"))
CAN_FINDINGS = Depends(contract_roles("listPhotoFindings"))
CAN_CONFIRM = Depends(contract_roles("confirmPhotoReading"))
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


def _where(lat: str | None, lon: str | None) -> tuple[float, float] | None:
    """Where the phone said it was, when it said."""
    if lat is None or lon is None:
        return None
    try:
        point = float(lat), float(lon)
    except ValueError:
        raise HTTPException(422, "lat and lon must be numbers") from None
    if not (-90 <= point[0] <= 90 and -180 <= point[1] <= 180):
        raise HTTPException(422, "lat or lon is out of range")
    return point


def _consent(raw: str | None) -> bool | None:
    if raw is None:
        return None
    if raw.lower() in ("true", "1", "yes"):
        return True
    if raw.lower() in ("false", "0", "no"):
        return False
    raise HTTPException(422, "consent must be true or false")


def _record_consent(engine, user_id: str) -> None:
    """Who agreed to which privacy note, and when. Once per person and version."""
    version = str(get_config_service().get("consent.notice_version") or "1")
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO app.consents (consent_id, user_id, notice_version) "
            "SELECT :i, u.user_id, :v FROM app.users u WHERE u.user_id = :u AND NOT EXISTS "
            "(SELECT 1 FROM app.consents c WHERE c.user_id = :u AND c.notice_version = :v)"),
            {"i": uuid.uuid4().hex, "u": user_id, "v": version})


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
        consent = _consent(_text(form, "consent"))
        if consent is not True:
            raise HTTPException(422, "Consent is needed before a photo can be uploaded")
        try:
            service.kind_for(viewer, kind)  # cheap checks first, before reading the file
            await run_in_threadpool(service.check_ticket, viewer, ticket_id)
            where = _where(_text(form, "lat"), _text(form, "lon"))
            data = await read_capped(file, max_bytes)
            record = await run_in_threadpool(
                service.create_upload, viewer, ticket_id=ticket_id, data=data, filename=file.filename,
                kind=kind, consent=consent)
        except UploadError as exc:
            raise _http(exc) from exc
    finally:
        await form.close()
    if engine := get_engine():
        _record_consent(engine, claims.sub)
        if flags := await run_in_threadpool(checks.record, engine, record.upload_id, ticket_id, data, where):
            tickets.add_event(engine, ticket_id, "proof.flag",
                              {"upload_id": record.upload_id, "note": "Photo " + ", ".join(flags)})
        # so that everyone on the ticket sees the photo in its history
        tickets.add_event(engine, ticket_id, "photo.added", {"upload_id": record.upload_id, "kind": record.kind})
        if get_config_service().get("vision.analyse_on_upload"):  # read in the background: the upload returns at once
            enqueue(engine, "analyse_upload", {"upload_id": record.upload_id})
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


@router.get("/tickets/{id}/photo-findings", operation_id="listPhotoFindings")
def list_photo_findings(id: str, claims: Claims = CAN_FINDINGS):
    """What the photos of one ticket show. The photo policy decides what each caller may see."""
    if (engine := get_engine()) is None:
        return {"items": []}
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        rows = conn.execute(text(
            "SELECT upload_id, adapter, status, caption, ocr_text, error_codes, unknown_codes, model, tags, quality, "
            "model_matches, confirmed FROM app.upload_analysis WHERE ticket_id = :t ORDER BY created_at"), {"t": id}).all()
    # the text on the photo and which service read it stay with the staff; a customer sees what it shows and the codes
    staff = claims.role != "customer"
    return {"items": [{"upload_id": r.upload_id, "status": r.status, "caption": r.caption, "error_codes": r.error_codes,
                       "unknown_codes": r.unknown_codes, "model": r.model, "tags": r.tags, "quality": r.quality,
                       "model_matches": r.model_matches if staff else None, "confirmed": r.confirmed,
                       **({"text": r.ocr_text, "adapter": r.adapter} if staff else {})} for r in rows]}


@router.post("/uploads/{id}/reading", operation_id="confirmPhotoReading")
def confirm_photo_reading(id: str, body: dict, claims: Claims = CAN_CONFIRM):
    """The customer's answer to "is this what your machine shows?". A "no" keeps the reading out of triage."""
    if not isinstance(body.get("confirmed"), bool):
        raise HTTPException(422, "confirmed must be true or false")
    if (engine := get_engine()) is None:
        raise HTTPException(404, "No reading for this photo")
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        done = conn.execute(text("UPDATE app.upload_analysis SET confirmed = :c WHERE upload_id = :u"),
                            {"c": body["confirmed"], "u": id}).rowcount
    if not done:
        raise HTTPException(404, "No reading for this photo")
    return {"upload_id": id, "confirmed": body["confirmed"]}
