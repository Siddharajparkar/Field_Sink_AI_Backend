"""What FIXORA checks around an answer: is the question about this job at all, and what a photo shows."""
import logging
import re

from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction
from app.modules.agents.graphs.copilot import vision
from app.modules.images.service import get_images_service
from app.modules.learning.image_cases import similar_photo_cases
from app.providers import registry as providers

log = logging.getLogger(__name__)
# words that ask for something the job record holds
_TOPICS = re.compile(r"\b(part|parts|stock|spare|cause|causes|fix|repair|replace|fault|error|code|history|before|"
                     r"previous|similar|hour|hours|long|time|job|jobs|work|schedule|customer|said|report|reported|"
                     r"problem|detail|details|procedure|safety|step|steps|tool|tools|check|test|machine|unit|issue|issues|solution|"
                     r"wrong|happening|explain|summary|overview|status)\b", re.IGNORECASE)
NO_PHOTO = "I could not read the photo: {reason}. Type the code on the screen instead."
UNKNOWN_CODE = "The photo shows {codes}, which is not a fault code of this machine."


def on_topic(question: str, facts: dict) -> bool:
    """Whether the job record can say anything about the question; otherwise there is no source for an answer."""
    if _TOPICS.search(question):
        return True
    job, fault = facts.get("job") or {}, facts.get("fault") or {}
    known = " ".join(str(v or "") for v in (job.get("summary"), job.get("model_name"), fault.get("title"),
                                            fault.get("code")))
    words = {w.lower() for w in re.findall(r"[\w-]{4,}", known)}
    return any(w.lower() in words for w in re.findall(r"[\w-]{4,}", question))


def read_photo(engine: Engine, llm, wo_id: str | None, upload_id: str) -> tuple[list[str], str, str]:
    """(fault codes seen, a note when it could not help, words describing the photo).
    Only a photo of this job's own ticket is opened."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text(
            "SELECT u.blob_path, u.caption, t.ticket_id, a.model_id FROM app.uploads u "
            "JOIN svc.work_orders w ON w.ticket_id = u.ticket_id JOIN svc.tickets t ON t.ticket_id = w.ticket_id "
            "LEFT JOIN svc.assets a ON a.asset_id = t.asset_id WHERE u.upload_id = :u AND w.wo_id = :w"),
            {"u": upload_id, "w": wo_id}).first()
    if row is None:
        return [], NO_PHOTO.format(reason="it is not a photo of this job"), ""
    caption = row.caption or ""
    with rls_transaction(engine, RlsContext.system()) as conn:
        stored = conn.execute(text("SELECT status, caption, ocr_text, error_codes, unknown_codes FROM app.upload_analysis "
                                   "WHERE upload_id = :u AND status IN ('read', 'nothing_found')"), {"u": upload_id}).first()
    if stored is not None:  # the photo was read when it came in: use that reading, no second call to the service
        words = f"{caption} {stored.caption or ''} {stored.ocr_text or ''}".strip()
        unknown = list(stored.unknown_codes or [])
        return ([*(stored.error_codes or []), *unknown], UNKNOWN_CODE.format(codes=", ".join(unknown)) if unknown else "",
                words)
    try:
        blobs = get_images_service().blobs
        seen = vision.extract(llm, lambda _ticket, _upload: blobs.get(row.blob_path), row.ticket_id, upload_id, None)
    except vision.PhotoError as exc:
        return [], NO_PHOTO.format(reason=exc), caption
    except Exception:
        log.warning("photo could not be read", exc_info=True)
        return [], NO_PHOTO.format(reason="it could not be read now"), caption
    codes = list(seen.error_codes)
    described = f"{caption} {seen.visible_text}".strip()
    if not codes:
        return [], "", described
    with rls_transaction(engine, RlsContext.system()) as conn:
        known = set(conn.execute(text("SELECT upper(code) FROM svc.fault_codes WHERE model_id = :m"),
                                 {"m": row.model_id}).scalars())
    unknown = [c for c in codes if c not in known]
    return codes, UNKNOWN_CODE.format(codes=", ".join(unknown)) if unknown else "", described


def similar_by_photo(engine: Engine, ctx: RlsContext, described: str, model_id: str | None,
                     tried: set[str]) -> list[dict]:
    """Earlier cases whose photos look like this one (643). By description; visual matching needs Azure (644)."""
    if not described.strip() or not get_config_service().get("flags.image_similarity"):
        return []
    try:
        found = similar_photo_cases(engine, ctx, described, providers.get_adapter("embedder"),
                                    get_images_service().blobs, model_id)
    except Exception:  # an answer without similar cases is better than no answer
        log.warning("photo case search failed", exc_info=True)
        return []
    return [c for c in found if c["case_id"] not in tried]
