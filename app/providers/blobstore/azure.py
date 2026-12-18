"""Azure Blob adapter.

Needs two environment variables (names only, values never in the repo):
  AZURE_STORAGE_CONNECTION_STRING   AZURE_STORAGE_CONTAINER
Not tested against a real account yet (no Azure resources at build time); unit tests use a stub client.
"""
import os
from datetime import UTC, datetime, timedelta

from app.providers.blobstore.interface import BlobNotFoundError

IS_FAKE = False


class AzureBlobStore:
    def __init__(self, container_client, account_name: str | None = None, account_key: str | None = None):
        self.container = container_client
        self.account_name = account_name
        self.account_key = account_key

    def put(self, path: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        from azure.storage.blob import ContentSettings

        self.container.upload_blob(path, data, overwrite=True, content_settings=ContentSettings(content_type=content_type))

    def get(self, path: str) -> bytes:
        from azure.core.exceptions import ResourceNotFoundError

        try:
            return self.container.download_blob(path).readall()
        except ResourceNotFoundError as exc:
            raise BlobNotFoundError(path) from exc

    def delete(self, path: str) -> None:
        from azure.core.exceptions import ResourceNotFoundError

        try:
            self.container.delete_blob(path)
        except ResourceNotFoundError:
            pass

    def link(self, path: str, ttl_seconds: int) -> str:
        from azure.storage.blob import BlobSasPermissions, generate_blob_sas

        token = generate_blob_sas(
            account_name=self.account_name, container_name=self.container.container_name, blob_name=path,
            account_key=self.account_key, permission=BlobSasPermissions(read=True),
            expiry=datetime.now(UTC) + timedelta(seconds=ttl_seconds))
        return f"{self.container.url}/{path}?{token}"


def create() -> AzureBlobStore:
    from azure.storage.blob import BlobServiceClient

    conn = os.environ.get("AZURE_STORAGE_CONNECTION_STRING")
    container = os.environ.get("AZURE_STORAGE_CONTAINER")
    if not conn or not container:
        raise RuntimeError("Set AZURE_STORAGE_CONNECTION_STRING and AZURE_STORAGE_CONTAINER.")
    service = BlobServiceClient.from_connection_string(conn)
    parts = dict(p.split("=", 1) for p in conn.split(";") if "=" in p)
    return AzureBlobStore(service.get_container_client(container), parts.get("AccountName"), parts.get("AccountKey"))
