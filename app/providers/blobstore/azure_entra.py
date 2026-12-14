"""Azure Blob adapter that signs in with Microsoft Entra ID (managed identity), no account key.

Select it with ADAPTERS__BLOBSTORE=azure_entra. Needs two environment variables (names only):
  AZURE_STORAGE_ACCOUNT_URL   for example https://<account>.blob.core.windows.net
  AZURE_STORAGE_CONTAINER     a PRIVATE container (public access off)
The identity (App Service managed identity in Azure, `az login` on a laptop) needs the role
"Storage Blob Data Contributor" on the container: it covers read, write, delete and the user delegation key.

Links are user delegation SAS: read-only, one blob, HTTPS only, short expiry. No storage key exists in the app.
Added for task FSA-401 next to azure.py (which signs with an account key and is left unchanged).
"""
import os
from datetime import UTC, datetime, timedelta

from app.providers.blobstore.interface import BlobNotFoundError

IS_FAKE = False
KEY_LIFETIME = timedelta(hours=1)   # how long one delegation key is reused for signing
KEY_SAFETY = timedelta(minutes=5)   # get a new key this long before the old one ends


class AzureEntraBlobStore:
    def __init__(self, service_client, container_client, clock=lambda: datetime.now(UTC)):
        self.service = service_client
        self.container = container_client
        self.clock = clock
        self._key = None
        self._key_expiry: datetime | None = None

    def put(self, path: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        from azure.storage.blob import ContentSettings

        self.container.upload_blob(path, data, overwrite=False, content_settings=ContentSettings(content_type=content_type))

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

    def _delegation_key(self, needed_until: datetime):
        if self._key is None or self._key_expiry is None or self._key_expiry - KEY_SAFETY < needed_until:
            start = self.clock() - timedelta(minutes=1)  # small allowance for clock skew
            expiry = max(start + KEY_LIFETIME, needed_until + KEY_SAFETY)
            self._key = self.service.get_user_delegation_key(key_start_time=start, key_expiry_time=expiry)
            self._key_expiry = expiry
        return self._key

    def link(self, path: str, ttl_seconds: int) -> str:
        from azure.storage.blob import BlobSasPermissions, generate_blob_sas

        expiry = self.clock() + timedelta(seconds=ttl_seconds)
        token = generate_blob_sas(
            account_name=self.service.account_name, container_name=self.container.container_name, blob_name=path,
            user_delegation_key=self._delegation_key(expiry), permission=BlobSasPermissions(read=True),
            expiry=expiry, protocol="https")
        return f"{self.container.url}/{path}?{token}"


def create() -> AzureEntraBlobStore:
    from azure.identity import DefaultAzureCredential
    from azure.storage.blob import BlobServiceClient

    url = os.environ.get("AZURE_STORAGE_ACCOUNT_URL")
    container = os.environ.get("AZURE_STORAGE_CONTAINER")
    if not url or not container:
        raise RuntimeError("Set AZURE_STORAGE_ACCOUNT_URL and AZURE_STORAGE_CONTAINER.")
    if not url.startswith("https://"):
        raise RuntimeError("AZURE_STORAGE_ACCOUNT_URL must start with https://")
    service = BlobServiceClient(account_url=url, credential=DefaultAzureCredential())
    return AzureEntraBlobStore(service, service.get_container_client(container))