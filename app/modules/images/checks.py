"""Photo proof checks (tasks 641, 642, 646). They flag a photo for the lead; they never refuse an upload."""
import io
import logging
import math
from datetime import UTC, datetime, timedelta

from PIL import Image, ImageFilter, ImageStat
from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction

log = logging.getLogger(__name__)
_EDITORS = ("photoshop", "gimp", "snapseed", "lightroom", "picsart")


def perceptual_hash(image: Image.Image) -> str:
    """64-bit difference hash: the same picture resized or re-saved gives (nearly) the same value."""
    small = image.convert("L").resize((9, 8))
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (small.getpixel((x, y)) > small.getpixel((x + 1, y)))
    return f"{bits:016x}"


def sharpness(image: Image.Image) -> float:
    gray = image.convert("L")
    gray.thumbnail((512, 512))
    edges = gray.filter(ImageFilter.FIND_EDGES)
    inner = edges.crop((2, 2, edges.width - 2, edges.height - 2)) if min(edges.size) > 8 else edges
    return ImageStat.Stat(inner).var[0]


def inspect(data: bytes, now: datetime | None = None) -> tuple[str, list[str]]:
    """(perceptual hash, what is wrong) read from the file as it was sent, before its metadata is removed."""
    now = now or datetime.now(UTC)
    flags = []
    with Image.open(io.BytesIO(data)) as image:
        exif = image.getexif()
        software = str(exif.get(0x0131) or "").lower()
        taken = exif.get_ifd(0x8769).get(0x9003) or exif.get(0x0132)
        if any(name in software for name in _EDITORS):
            flags.append("edited with a photo program")
        try:
            when = datetime.strptime(str(taken), "%Y:%m:%d %H:%M:%S").replace(tzinfo=UTC) if taken else None
        except ValueError:
            when = None
        if when and now - when > timedelta(hours=get_config_service().get("proof.max_photo_age_hours")):
            flags.append("taken long before it was sent")
        if sharpness(image) < get_config_service().get("proof.min_sharpness"):
            flags.append("blurry or blank")
        return perceptual_hash(image), flags


def _metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    (lat1, lon1), (lat2, lon2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 12_742_000 * math.asin(math.sqrt(h))


def _close(a: str, b: str) -> bool:
    return (int(a, 16) ^ int(b, 16)).bit_count() <= 4


def record(engine: Engine, upload_id: str, ticket_id: str, data: bytes,
           where: tuple[float, float] | None = None) -> list[str]:
    """Check one stored photo and save what was found. Returns the flags."""
    try:
        phash, flags = inspect(data)
    except Exception:  # a photo we could store but not analyse is not a reason to fail the upload
        log.warning("photo checks failed for %s", upload_id, exc_info=True)
        return []
    with rls_transaction(engine, RlsContext.system()) as conn:
        others = conn.execute(text(
            "SELECT u.phash, u.original_sha256 = (SELECT original_sha256 FROM app.uploads WHERE upload_id = :u) AS same "
            "FROM app.uploads u WHERE u.ticket_id <> :t ORDER BY u.created_at DESC LIMIT 2000"),
            {"u": upload_id, "t": ticket_id}).all()
        flat = int(phash, 16) == 0  # a plain surface: every such picture hashes alike
        if any(o.same or (not flat and o.phash and _close(phash, o.phash)) for o in others):
            flags.append("already used on another ticket")
        if where:
            site = conn.execute(text(
                "SELECT s.lat, s.lon FROM svc.tickets t JOIN svc.assets a USING (asset_id) JOIN svc.sites s "
                "USING (site_id) WHERE t.ticket_id = :t"), {"t": ticket_id}).first()
            known = site is not None and site.lat is not None and site.lon is not None
            if known and _metres(where, (site.lat, site.lon)) > get_config_service().get("proof.max_distance_m"):
                flags.append("taken far from the site")
        conn.execute(text(
            "UPDATE app.uploads SET phash = :p, trust = :tr, location = CAST(:l AS jsonb) WHERE upload_id = :u"),
            {"p": phash, "tr": "flagged" if flags else "ok", "u": upload_id,
             "l": f'{{"lat": {where[0]}, "lon": {where[1]}}}' if where else None})
    return flags
