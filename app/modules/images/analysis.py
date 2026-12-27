"""What is on a photo, read once and kept (app.upload_analysis).

A background job (analyse_upload) reads each stored photo: the text and codes on it, what it shows, whether it is dark or
blurry, and whether the model on its label is the machine of the ticket. Triage, FIXORA, the rework brief and the
screens then use the saved row and never ask the vision service again for a photo already read.

A reading is never trusted: a code counts only when the machine's catalogue has it; the rest is kept apart as
`unknown_codes`, so the person can be asked. A photo that could not be read is saved as such and never blocks the ticket.
"""
import io
import json
import logging
import re

from PIL import Image, ImageFilter, ImageStat
from sqlalchemy import Engine, text

from app.core.config_service import ConfigService
from app.db.rls import RlsContext, rls_transaction
from app.modules.agents.graphs.copilot import vision
from app.modules.tickets import service as tickets

log = logging.getLogger(__name__)


def judge_quality(picture: bytes, min_brightness: float, min_sharpness: float) -> str:
    """ok, dark or blurry, from the picture alone (no service). Both limits are config values."""
    with Image.open(io.BytesIO(picture)) as img:
        grey = img.convert("L")
        grey.thumbnail((800, 800))
        if ImageStat.Stat(grey).mean[0] < min_brightness:
            return "dark"
        if ImageStat.Stat(grey.filter(ImageFilter.FIND_EDGES)).var[0] < min_sharpness:
            return "blurry"
    return "ok"


def _same_model(read: str | None, *known: str | None) -> bool | None:
    """True or False when a model was read; None when nothing was read (nothing to compare)."""
    flat = re.sub(r"[^a-z0-9]", "", (read or "").lower())
    if not flat:
        return None
    names = [re.sub(r"[^a-z0-9]", "", (k or "").lower()) for k in known]
    return any(n and (n in flat or flat in n) for n in names)


def analyse(engine: Engine, config: ConfigService, llm, upload_id: str) -> str:
    """Read one photo and save the result. Returns read, nothing_found, failed or skipped."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text(
            "SELECT u.ticket_id, u.blob_path, u.upload_id, a.model_id, a.serial_no, m.name AS model_name "
            "FROM app.uploads u JOIN svc.tickets t ON t.ticket_id = u.ticket_id "
            "LEFT JOIN svc.assets a ON a.asset_id = t.asset_id LEFT JOIN svc.product_models m ON m.model_id = a.model_id "
            "WHERE u.upload_id = :u"), {"u": upload_id}).first()
        if row is None:
            return "skipped"
        if conn.execute(text("SELECT 1 FROM app.upload_analysis WHERE upload_id = :u"), {"u": upload_id}).first():
            return "skipped"  # read already: no second call to the service
        done = conn.execute(text("SELECT count(*) FROM app.upload_analysis WHERE ticket_id = :t"),
                            {"t": row.ticket_id}).scalar_one()
    if done >= int(config.get("vision.max_per_ticket")):
        return "skipped"

    save = {"upload_id": upload_id, "ticket_id": row.ticket_id, "adapter": "", "status": "failed", "caption": None,
            "ocr": None, "codes": "[]", "unknown": "[]", "model": None, "tags": "[]", "quality": None,
            "matches": None, "hash": None, "error": None}
    try:
        from app.modules.images.service import get_images_service

        blobs = get_images_service().blobs
        picture = blobs.get(row.blob_path)
        facts = vision.extract(llm, lambda _t, _u: picture, row.ticket_id, upload_id, None)
        with rls_transaction(engine, RlsContext.system()) as conn:
            known = set(conn.execute(text("SELECT upper(code) FROM svc.fault_codes WHERE model_id = :m"),
                                     {"m": row.model_id}).scalars())
        sure = [c for c in facts.error_codes if c in known]
        save.update(adapter=facts.adapter, caption=facts.caption or None, ocr=facts.visible_text or None,
                    codes=json.dumps(sure), unknown=json.dumps([c for c in facts.error_codes if c not in known]),
                    model=facts.model, tags=json.dumps(list(facts.tags)), hash=facts.sha256,
                    matches=_same_model(facts.model, row.model_id, row.model_name, row.serial_no),
                    quality=judge_quality(picture, float(config.get("vision.min_brightness")),
                                          float(config.get("vision.min_sharpness"))),
                    status="read" if (sure or facts.error_codes or facts.model or facts.visible_text or facts.caption)
                    else "nothing_found")
    except Exception as exc:  # a photo that cannot be read is saved as such; the ticket goes on without it
        log.warning("photo %s could not be read", upload_id, exc_info=True)
        save.update(adapter=save["adapter"] or "none", error=type(exc).__name__)
    if save["adapter"] not in ("", "none"):  # a call to the service was made: it is counted with the AI spending
        price = config.get("vision.cost_per_call")
        with rls_transaction(engine, RlsContext.system()) as conn:
            conn.execute(text("INSERT INTO app.agent_runs (run_id, ticket_id, graph, status, cost, finished_at) "
                              "VALUES (:r, :t, 'photo_read', :s, :c, now())"),
                         {"r": f"vis-{upload_id}", "t": row.ticket_id, "s": "ok" if save["error"] is None else "failed",
                          "c": price})
    with rls_transaction(engine, RlsContext.system()) as conn:
        conn.execute(text(
            "INSERT INTO app.upload_analysis (upload_id, ticket_id, adapter, status, caption, ocr_text, error_codes, "
            "unknown_codes, model, tags, quality, model_matches, picture_hash, error) VALUES (:upload_id, :ticket_id, "
            ":adapter, :status, :caption, :ocr, CAST(:codes AS jsonb), CAST(:unknown AS jsonb), :model, "
            "CAST(:tags AS jsonb), :quality, :matches, :hash, :error) ON CONFLICT (upload_id) DO NOTHING"), save)
    if save["status"] == "read":
        tickets.add_event(engine, row.ticket_id, "photo.read",
                          {"upload_id": upload_id, "codes": json.loads(save["codes"]), "caption": save["caption"],
                           "quality": save["quality"]})
        if save["matches"] is False:  # the label is not this machine: the lead is told on the ticket
            tickets.add_event(engine, row.ticket_id, "proof.flag",
                              {"upload_id": upload_id, "note": f"The photo shows model '{save['model']}', not the ticket's machine"})
    return save["status"]


def findings(engine: Engine, ticket_id: str) -> list[dict]:
    """What the photos of a ticket show, oldest first. Unread and unreadable photos are left out."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text(
            "SELECT upload_id, adapter, status, caption, ocr_text, error_codes, unknown_codes, model, tags, quality, "
            "model_matches, confirmed FROM app.upload_analysis WHERE ticket_id = :t AND status = 'read' "
            "ORDER BY created_at"), {"t": ticket_id}).all()
    return [{"upload_id": r.upload_id, "caption": r.caption, "text": r.ocr_text, "error_codes": r.error_codes,
             "unknown_codes": r.unknown_codes, "model": r.model, "tags": r.tags, "quality": r.quality,
             "model_matches": r.model_matches, "confirmed": r.confirmed} for r in rows]


def photo_words(found: list[dict]) -> list[str]:
    """The words triage reads from photos: what each one shows and the catalogue codes on it. A customer who said
    the reading is wrong (confirmed = false) is believed, and that photo is left out."""
    words = []
    for f in found:
        if f["confirmed"] is False:
            continue
        line = " ".join(p for p in (f["caption"], "Error code " + ", ".join(f["error_codes"]) if f["error_codes"] else "") if p)
        if line:
            words.append(line)
    return words


