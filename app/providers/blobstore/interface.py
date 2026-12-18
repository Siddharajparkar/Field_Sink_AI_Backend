"""BlobStore port: private files (photos, source documents)."""
from typing import Protocol


class BlobNotFoundError(KeyError):
    pass


class BlobStorePort(Protocol):
    def put(self, path: str, data: bytes, content_type: str = "application/octet-stream") -> None: ...

    def get(self, path: str) -> bytes:
        """Raises BlobNotFoundError."""

    def delete(self, path: str) -> None: ...

    def link(self, path: str, ttl_seconds: int) -> str:
        """Short-lived link to the file."""
