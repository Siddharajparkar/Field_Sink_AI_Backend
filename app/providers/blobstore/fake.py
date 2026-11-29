"""Fake blob store: in memory."""
from app.providers.blobstore.interface import BlobNotFoundError

IS_FAKE = True


class FakeBlobStore:
    def __init__(self):
        self.files: dict[str, tuple[bytes, str]] = {}

    def put(self, path: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        self.files[path] = (data, content_type)

    def get(self, path: str) -> bytes:
        if path not in self.files:
            raise BlobNotFoundError(path)
        return self.files[path][0]

    def delete(self, path: str) -> None:
        self.files.pop(path, None)

    def link(self, path: str, ttl_seconds: int) -> str:
        if path not in self.files:
            raise BlobNotFoundError(path)
        return f"fake-blob://{path}?ttl={ttl_seconds}"


def create() -> FakeBlobStore:
    return FakeBlobStore()
