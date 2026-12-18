"""Blob store in a folder on this machine, for local runs. Photos survive a restart.

LOCAL_BLOB_DIR names the folder (default: .fieldserve/blobs in the user folder). A link is a data: URL, so the
browser can show the picture without a public file route. Marked fake: production uses ADAPTERS__BLOBSTORE=azure.
"""
import base64
import os
from pathlib import Path

from app.providers.blobstore.interface import BlobNotFoundError

IS_FAKE = True


class LocalBlobStore:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def _file(self, path: str) -> Path:
        file = (self.root / path).resolve()
        if not file.is_relative_to(self.root):
            raise BlobNotFoundError(path)
        return file

    def put(self, path: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        file = self._file(path)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)

    def get(self, path: str) -> bytes:
        file = self._file(path)
        if not file.is_file():
            raise BlobNotFoundError(path)
        return file.read_bytes()

    def delete(self, path: str) -> None:
        self._file(path).unlink(missing_ok=True)

    def link(self, path: str, ttl_seconds: int) -> str:
        kind = "image/jpeg" if path.endswith(".jpg") else "application/octet-stream"
        return f"data:{kind};base64,{base64.b64encode(self.get(path)).decode()}"


def create() -> LocalBlobStore:
    return LocalBlobStore(Path(os.environ.get("LOCAL_BLOB_DIR") or Path.home() / ".fieldserve" / "blobs"))
