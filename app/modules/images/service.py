"""images module logic. Other modules call these functions, never this module's tables.

Upload flow: size-capped read -> ticket checks (access.py) -> clean JPEG (processing.py) -> private Blob ->
row in app.uploads. If the row cannot be written, the Blob file is deleted again so no orphan is left.
Read flow: row -> same ticket check -> short-lived read-only link from the blobstore port. Links are never
stored and never logged.
"""
import logging
import re
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

from app.core.config_service import ConfigService
from app.modules.images.access import (
    FixtureTicketDirectory,
    PgTicketDirectory,
    TicketDirectory,
    Viewer,
    can_access_ticket,
    ticket_exists,
)
from app.modules.images.processing import ImageRejected, sha256_hex, to_clean_jpeg
from app.modules.images.repository import MemoryUploadRepository, PgUploadRepository, UploadRecord
from app.providers.blobstore.interface import BlobStorePort

log = logging.getLogger(__name__)

TICKET_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")  # also keeps the Blob path safe
BAD_TICKET_ID = "ticket_id may only contain letters, digits, '-' and '_' (max 64)"
KINDS_BY_ROLE = {"customer": ("customer",), "engineer": ("before", "after")}
READ_CHUNK = 1024 * 1024
MB = 1024 * 1024


class UploadError(Exception):
    """A refusal the API turns into an RFC 7807 answer with this status."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class Readable(Protocol):
    async def read(self, size: int = -1) -> bytes: ...


class Repository(Protocol):
    def insert(self, record: UploadRecord) -> UploadRecord: ...

    def get(self, upload_id: str) -> UploadRecord | None: ...


@dataclass(frozen=True)
class Limits:
    max_bytes: int
    max_pixels: int
    jpeg_quality: int
    link_ttl_seconds: int

    @classmethod
    def from_config(cls, config: ConfigService) -> "Limits":
        return cls(max_bytes=config.require("images.max_upload_mb") * MB,
                   max_pixels=config.require("images.max_pixels"),
                   jpeg_quality=config.require("images.jpeg_quality"),
                   link_ttl_seconds=config.require("images.link_ttl_seconds"))


def clean_filename(name: str | None) -> str | None:
    """For display only. Never used to build a path."""
    if not name:
        return None
    base = re.split(r"[\\/]", name)[-1]
    base = "".join(ch for ch in base if unicodedata.category(ch)[0] != "C").strip()
    return base[:255] or None


def blob_path_for(ticket_id: str, upload_id: str) -> str:
    """<ticket_id>/attachments/<uuid>.jpg - built only from a checked ticket id and our own uuid."""
    if not TICKET_ID.fullmatch(ticket_id):
        raise UploadError(422, BAD_TICKET_ID)
    return f"{ticket_id}/attachments/{upload_id}.jpg"


async def read_capped(source: Readable, max_bytes: int) -> bytes:
    """Reads at most max_bytes; one byte more means 413. Never reads an unbounded file into memory."""
    chunks, total = [], 0
    while chunk := await source.read(READ_CHUNK):
        total += len(chunk)
        if total > max_bytes:
            raise UploadError(413, f"File is larger than {max_bytes // MB} MB")
        chunks.append(chunk)
    return b"".join(chunks)


class ImagesService:
    def __init__(self, repository: Repository, directory: TicketDirectory, blobs: BlobStorePort,
                 config: ConfigService, clock=lambda: datetime.now(UTC)):
        self.repository = repository
        self.directory = directory
        self.blobs = blobs
        self.config = config
        self.clock = clock

    def limits(self) -> Limits:
        return Limits.from_config(self.config)

    # ---------- checks ----------
    def check_ticket(self, viewer: Viewer, ticket_id: str) -> None:
        if not TICKET_ID.fullmatch(ticket_id):
            raise UploadError(422, BAD_TICKET_ID)
        if not ticket_exists(self.directory, ticket_id):
            raise UploadError(404, f"Ticket not found: {ticket_id}")
        if not can_access_ticket(self.directory, viewer, ticket_id):
            raise UploadError(403, "You do not have access to this ticket")

    @staticmethod
    def kind_for(viewer: Viewer, kind: str | None) -> str:
        allowed = KINDS_BY_ROLE.get(viewer.role)
        if not allowed:
            raise UploadError(403, "This role may not upload images")
        kind = kind or allowed[0]
        if kind not in allowed:
            raise UploadError(422, f"kind must be one of {list(allowed)} for role {viewer.role}")
        return kind

    # ---------- upload ----------
    def create_upload(self, viewer: Viewer, *, ticket_id: str, data: bytes, filename: str | None,
                      kind: str | None = None, consent: bool | None = None) -> UploadRecord:
        """data has already been read with read_capped. Returns the stored record."""
        limits = self.limits()
        kind = self.kind_for(viewer, kind)
        self.check_ticket(viewer, ticket_id)
        if len(data) > limits.max_bytes:
            raise UploadError(413, f"File is larger than {limits.max_bytes // MB} MB")
        try:
            clean = to_clean_jpeg(data, max_pixels=limits.max_pixels, quality=limits.jpeg_quality)
        except ImageRejected as exc:
            raise UploadError(exc.status, exc.message) from exc

        self._screen(clean.data)

        upload_id = uuid.uuid4().hex
        path = blob_path_for(ticket_id, upload_id)
        record = UploadRecord(
            upload_id=upload_id, ticket_id=ticket_id, kind=kind, status="stored", blob_path=path,
            original_filename=clean_filename(filename), content_type=clean.content_type,
            original_content_type=clean.original_content_type, size_bytes=len(clean.data),
            original_size_bytes=len(data), sha256=clean.sha256, original_sha256=sha256_hex(data),
            width=clean.width, height=clean.height, consent=consent, created_by=viewer.user_id)

        try:
            self.blobs.put(path, clean.data, content_type=clean.content_type)
        except Exception as exc:  # any storage failure: no row is written
            log.error("upload %s: blob write failed for ticket %s (%s)", upload_id, ticket_id, type(exc).__name__)
            raise UploadError(503, "Image storage is unavailable; please try again") from exc

        try:
            stored = self.repository.insert(record)
        except Exception as exc:
            log.error("upload %s: database write failed (%s)", upload_id, type(exc).__name__)
            self._remove_orphan(path, upload_id)
            raise UploadError(500, "The upload could not be saved; please try again") from exc

        log.info("upload %s stored for ticket %s by %s (%s -> %s bytes)", upload_id, ticket_id,
                 viewer.user_id, record.original_size_bytes, record.size_bytes)
        return stored

    def _screen(self, picture: bytes) -> None:
        """Content Safety looks at the picture before it is stored (vision.safety_check). The guard fails closed: if it
        cannot be asked, the photo is not kept and the person is told to try again."""
        if not self.config.get("vision.safety_check"):
            return
        from app.providers import registry

        verdict = registry.get_adapter("guard").check_image(picture)
        if verdict.allowed:
            return
        if any(r.startswith("guard unavailable") for r in verdict.reasons):
            raise UploadError(503, "The photo could not be checked right now; please try again")
        log.info("photo refused by the content check: %s", ", ".join(verdict.reasons))
        raise UploadError(422, "This photo cannot be accepted. Please take a photo of the machine or its screen.")

    def _remove_orphan(self, path: str, upload_id: str) -> None:
        try:
            self.blobs.delete(path)
        except Exception:  # do not hide it: someone must clean it up by hand
            log.exception("upload %s: ORPHAN BLOB left at %s; delete failed", upload_id, path)

    # ---------- read ----------
    def get_upload(self, viewer: Viewer, upload_id: str) -> UploadRecord:
        record = self.repository.get(upload_id)
        if record is None:
            raise UploadError(404, f"Upload not found: {upload_id}")
        if not can_access_ticket(self.directory, viewer, record.ticket_id):
            raise UploadError(403, "You do not have access to this upload")
        return record

    def read_link(self, viewer: Viewer, upload_id: str) -> dict:
        record = self.get_upload(viewer, upload_id)
        ttl = self.limits().link_ttl_seconds
        expires_at = self.clock() + timedelta(seconds=ttl)
        try:
            url = self.blobs.link(record.blob_path, ttl)
        except Exception as exc:
            log.error("upload %s: read link failed (%s)", upload_id, type(exc).__name__)
            raise UploadError(502, "Could not create a link to the image") from exc
        log.info("upload %s: read link issued to %s for %ss", upload_id, viewer.user_id, ttl)  # never the URL
        return {"upload_id": upload_id, "url": url, "expires_in": ttl,
                "expires_at": expires_at.strftime("%Y-%m-%dT%H:%M:%SZ")}


# ---------- wiring: Postgres when DATABASE_URL is set, memory and fixtures otherwise ----------
_memory_repository = MemoryUploadRepository()


def get_images_service() -> ImagesService:
    """FastAPI dependency. Tests replace it with app.dependency_overrides."""
    from app.core.deps import get_config_service, get_engine
    from app.providers import registry

    engine = get_engine()
    repository = PgUploadRepository(engine) if engine else _memory_repository
    directory = PgTicketDirectory(engine) if engine else FixtureTicketDirectory()
    return ImagesService(repository, directory, registry.get_adapter("blobstore"), get_config_service())