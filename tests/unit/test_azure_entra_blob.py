"""FSA-401: the Entra ID blob adapter signs read-only, HTTPS-only, one-blob links with a user delegation key.
Also checks the read-only scope of the existing account-key adapter's links."""
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from azure.storage.blob import UserDelegationKey

from app.providers import registry
from app.providers.blobstore import azure as blob_azure
from app.providers.blobstore import azure_entra
from tests.unit.test_azure_adapters import StubContainer

NOW = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)


class StubService:
    account_name = "acct"

    def __init__(self):
        self.calls = []

    def get_user_delegation_key(self, key_start_time, key_expiry_time):
        self.calls.append((key_start_time, key_expiry_time))
        key = UserDelegationKey()
        key.signed_oid, key.signed_tid, key.signed_service, key.signed_version = "oid", "tid", "b", "2025-01-05"
        key.signed_start = key_start_time.strftime("%Y-%m-%dT%H:%M:%SZ")
        key.signed_expiry = key_expiry_time.strftime("%Y-%m-%dT%H:%M:%SZ")
        key.value = "a2V5"
        return key


def sas(link):
    parts = urlsplit(link)
    return parts, {k: v[0] for k, v in parse_qs(parts.query).items()}


def test_link_is_read_only_https_one_blob_and_expires_on_time():
    clock = SimpleNamespace(now=NOW)
    store = azure_entra.AzureEntraBlobStore(StubService(), StubContainer(), clock=lambda: clock.now)
    parts, q = sas(store.link("TKT-1/attachments/abc.jpg", 300))
    assert parts.scheme == "https" and parts.path == "/c/TKT-1/attachments/abc.jpg"
    assert q["sp"] == "r" and q["spr"] == "https" and q["sr"] == "b"  # read, HTTPS only, a single blob
    assert q["se"] == (NOW + timedelta(seconds=300)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert q["skoid"] == "oid" and "sig" in q  # signed by a user delegation key, not an account key


def test_delegation_key_is_reused_then_renewed():
    service, clock = StubService(), SimpleNamespace(now=NOW)
    store = azure_entra.AzureEntraBlobStore(service, StubContainer(), clock=lambda: clock.now)
    store.link("a.jpg", 300)
    store.link("b.jpg", 300)
    assert len(service.calls) == 1
    clock.now = NOW + timedelta(minutes=56)  # old key would end before this link does
    store.link("c.jpg", 300)
    assert len(service.calls) == 2


def test_put_never_overwrites_and_sets_jpeg_type():
    seen = {}

    class Container(StubContainer):
        def upload_blob(self, path, data, overwrite, content_settings):
            seen.update(overwrite=overwrite, content_type=content_settings.content_type)

    azure_entra.AzureEntraBlobStore(StubService(), Container()).put("x.jpg", b"1", "image/jpeg")
    assert seen == {"overwrite": False, "content_type": "image/jpeg"}


def test_create_needs_https_account_url(monkeypatch):
    monkeypatch.delenv("AZURE_STORAGE_ACCOUNT_URL", raising=False)
    monkeypatch.setenv("AZURE_STORAGE_CONTAINER", "uploads")
    with pytest.raises(RuntimeError, match="Set"):
        registry._entry("blobstore", "azure_entra").factory()
    monkeypatch.setenv("AZURE_STORAGE_ACCOUNT_URL", "http://acct.blob.core.windows.net")
    with pytest.raises(RuntimeError, match="https"):
        azure_entra.create()
    assert registry.is_fake("blobstore", "azure_entra") is False


def test_account_key_adapter_links_are_read_only_too():
    _, q = sas(blob_azure.AzureBlobStore(StubContainer(), "acct", "a2V5").link("p/x.jpg", 300))
    assert q["sp"] == "r" and q["sr"] == "b"