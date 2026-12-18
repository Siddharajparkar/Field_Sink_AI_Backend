"""Azure adapters with stub clients (no Azure resources exist yet, so nothing is called for real)."""
from types import SimpleNamespace

import pytest

from app.providers import registry
from app.providers.blobstore import azure as blob_azure
from app.providers.blobstore.interface import BlobNotFoundError
from app.providers.embedder.azure import AzureEmbedder
from app.providers.llm.azure import AzureLLM


def test_azure_llm_maps_response():
    resp = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="hello"))],
                           usage=SimpleNamespace(prompt_tokens=3, completion_tokens=1))
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kw: resp)))
    out = AzureLLM(client, "dep").complete([{"role": "user", "content": "hi"}])
    assert (out.text, out.tokens_in, out.tokens_out) == ("hello", 3, 1)


def test_azure_embedder_maps_response():
    resp = SimpleNamespace(data=[SimpleNamespace(embedding=[0.1, 0.2]), SimpleNamespace(embedding=[0.3, 0.4])])
    client = SimpleNamespace(embeddings=SimpleNamespace(create=lambda **kw: resp))
    assert AzureEmbedder(client, "dep", 2).embed(["a", "b"]) == [[0.1, 0.2], [0.3, 0.4]]


class StubContainer:
    container_name = "c"
    url = "https://acct.blob.core.windows.net/c"

    def __init__(self):
        self.files = {}

    def upload_blob(self, path, data, overwrite, content_settings):
        self.files[path] = data

    def download_blob(self, path):
        from azure.core.exceptions import ResourceNotFoundError

        if path not in self.files:
            raise ResourceNotFoundError("missing")
        return SimpleNamespace(readall=lambda: self.files[path])

    def delete_blob(self, path):
        from azure.core.exceptions import ResourceNotFoundError

        if path not in self.files:
            raise ResourceNotFoundError("missing")
        del self.files[path]


def test_azure_blob_roundtrip_and_sas_link():
    store = blob_azure.AzureBlobStore(StubContainer(), "acct", "a2V5")  # base64 of "key"
    store.put("p/x.jpg", b"abc", "image/jpeg")
    assert store.get("p/x.jpg") == b"abc"
    link = store.link("p/x.jpg", 60)
    assert link.startswith("https://acct.blob.core.windows.net/c/p/x.jpg?") and "sig=" in link
    store.delete("p/x.jpg")
    store.delete("p/x.jpg")  # deleting twice is fine
    with pytest.raises(BlobNotFoundError):
        store.get("p/x.jpg")


@pytest.mark.parametrize("port", ["blobstore", "llm", "embedder"])
def test_azure_create_names_missing_variables(port, monkeypatch):
    for var in ("AZURE_STORAGE_CONNECTION_STRING", "AZURE_STORAGE_CONTAINER", "AZURE_OPENAI_CHAT_DEPLOYMENT",
                "AZURE_OPENAI_EMBED_DEPLOYMENT", "AZURE_OPENAI_ENDPOINT"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(RuntimeError, match="Set|Missing"):
        registry._entry(port, "azure").factory()
    assert registry.is_fake(port, "azure") is False
