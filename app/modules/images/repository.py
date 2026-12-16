"""Upload records in app.uploads (the attachments table). Postgres when DATABASE_URL is set, memory otherwise.

Same pattern as app/core/deps.py: the memory store is for dev and tests without a database.
Only this module touches app.uploads; other modules call images.service functions.
"""
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction


@dataclass(frozen=True)
class UploadRecord:
    upload_id: str
    ticket_id: str
    kind: str
    status: str
    blob_path: str
    original_filename: str | None
    content_type: str
    original_content_type: str
    size_bytes: int
    original_size_bytes: int
    sha256: str
    original_sha256: str
    width: int
    height: int
    consent: bool | None
    created_by: str | None
    created_at: datetime | None = None
    caption: str | None = None

    def view(self) -> dict:
        """API shape (C1 Upload). blob_path stays inside the backend."""
        out = asdict(self)
        out.pop("blob_path")
        out.pop("consent")
        out.pop("created_at")
        if self.created_at:
            out["created_at"] = self.created_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        return out


COLUMNS = ("upload_id", "ticket_id", "kind", "status", "blob_path", "original_filename", "content_type",
           "original_content_type", "size_bytes", "original_size_bytes", "sha256", "original_sha256",
           "width", "height", "consent", "created_by")


class MemoryUploadRepository:
    def __init__(self):
        self.rows: dict[str, UploadRecord] = {}

    def insert(self, record: UploadRecord) -> UploadRecord:
        if record.upload_id in self.rows:
            raise ValueError(f"duplicate upload_id {record.upload_id}")
        stored = replace(record, created_at=datetime.now(UTC))
        self.rows[record.upload_id] = stored
        return stored

    def get(self, upload_id: str) -> UploadRecord | None:
        return self.rows.get(upload_id)


class PgUploadRepository:
    """Runs as the system (row-level security shows nothing without a caller). ImagesService checks the person's
    access to the ticket before every insert and before it hands out a record."""

    def __init__(self, engine: Engine):
        self.engine = engine

    def insert(self, record: UploadRecord) -> UploadRecord:
        """One transaction: committed on success, rolled back on any error."""
        params = {name: getattr(record, name) for name in COLUMNS}
        sql = (f"INSERT INTO app.uploads ({', '.join(COLUMNS)}) VALUES ({', '.join(':' + n for n in COLUMNS)}) "
               "RETURNING created_at")
        with rls_transaction(self.engine, RlsContext.system()) as conn:
            created_at = conn.execute(text(sql), params).scalar_one()
        return replace(record, created_at=created_at)

    def get(self, upload_id: str) -> UploadRecord | None:
        sql = f"SELECT {', '.join(COLUMNS)}, created_at, caption FROM app.uploads WHERE upload_id = :id"
        with rls_transaction(self.engine, RlsContext.system()) as conn:
            row = conn.execute(text(sql), {"id": upload_id}).mappings().first()
        return UploadRecord(**row) if row else None