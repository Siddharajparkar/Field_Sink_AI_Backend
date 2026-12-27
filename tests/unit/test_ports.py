import pytest

from app.core.settings import Settings
from app.providers import registry
from app.providers.blobstore.fake import FakeBlobStore
from app.providers.blobstore.interface import BlobNotFoundError
from app.providers.embedder.fake import FakeEmbedder
from app.providers.guard.fake import FakeGuard
from app.providers.llm.fake import FakeLLM
from app.providers.notifier.fake import FakeNotifier
from app.providers.notifier.interface import NotificationMessage
from app.providers.service_system.fake import FakeServiceSystem
from app.providers.vectorstore.fake import FakeVectorStore
from app.providers.vectorstore.interface import VectorDoc


def test_llm_fake_scripted_and_default():
    llm = FakeLLM(replies=["first"])
    assert llm.complete([{"role": "user", "content": "hi"}]).text == "first"
    assert llm.complete([{"role": "user", "content": "hello"}]).text == "FAKE-LLM: hello"
    assert len(llm.calls) == 2


def test_embedder_is_deterministic():
    e = FakeEmbedder()
    a, b = e.embed(["same", "same"])
    assert a == b and len(a) == e.dimensions
    assert e.embed(["other"])[0] != a


def test_vectorstore_search_filter_and_idempotent_upsert():
    emb, store = FakeEmbedder(), FakeVectorStore()
    docs = [VectorDoc(f"d:{i}:0", emb.embed([t])[0], {"acl_role": role, "text": t})
            for i, (t, role) in enumerate([("alpha", "engineer"), ("beta", "lead")])]
    store.upsert(docs)
    store.upsert(docs)  # a re-run changes nothing
    assert len(store.docs) == 2
    hits = store.search(emb.embed(["alpha"])[0], top_k=2)
    assert hits[0].id == "d:0:0"
    only_lead = store.search(emb.embed(["alpha"])[0], filters={"acl_role": "lead"})
    assert [h.id for h in only_lead] == ["d:1:0"]
    store.delete(["d:0:0"])
    assert "d:0:0" not in store.docs


def test_guard_blocks_marked_text():
    g = FakeGuard()
    assert g.check("fine").allowed
    result = g.check("bad [[block]] text")
    assert not result.allowed and result.reasons


def test_blobstore_roundtrip_and_missing():
    b = FakeBlobStore()
    b.put("a/b.jpg", b"123", "image/jpeg")
    assert b.get("a/b.jpg") == b"123"
    assert "a/b.jpg" in b.link("a/b.jpg", 60)
    b.delete("a/b.jpg")
    with pytest.raises(BlobNotFoundError):
        b.get("a/b.jpg")


def test_notifier_records():
    n = FakeNotifier()
    n.send(NotificationMessage("u1", "approval", "text"))
    assert n.sent[0].user_id == "u1"


def test_service_system_reads_fixtures_and_creates_ticket():
    s = FakeServiceSystem()
    assert s.get_ticket("t-1")["status"] == "new"
    assert s.get_asset("a-1")["model_id"] == "m-x100"
    assert s.get_work_order("wo-1")["ticket_id"] == "t-2"
    assert s.get_ticket("nope") is None
    t = s.create_ticket("c-1", "a-1", "broken")
    assert s.get_ticket(t["ticket_id"])["summary"] == "broken"


@pytest.mark.parametrize("port", registry.PORTS)
def test_every_port_has_fake_and_azure_files(port):
    assert registry.is_fake(port, "fake") is True
    assert registry.is_fake(port, "azure") is False


@pytest.mark.parametrize("port", registry.PORTS)
def test_default_selection_is_fake_and_instance_is_shared(port):
    settings = Settings()
    registry.reset_instances()
    assert registry.selected(settings)[port] == {"reranker": "rules", "vision": "llm"}.get(port, "fake")
    assert registry.get_adapter(port, settings) is registry.get_adapter(port, settings)


def test_selection_by_config_value_and_unknown_adapter():
    settings = Settings(adapters={"notifier": "azure"})
    assert registry.selected(settings)["notifier"] == "azure"
    with pytest.raises(RuntimeError, match="AZURE_COMMUNICATION_CONNECTION_STRING"):  # it asks for its settings by name
        registry.get_adapter("notifier", settings)
    with pytest.raises(registry.UnknownAdapterError):
        registry.get_adapter("notifier", Settings(adapters={"notifier": "does_not_exist"}))


def test_there_is_no_otp_port_any_more():
    assert "otp_delivery" not in registry.PORTS and len(registry.PORTS) == 9


def test_embedder_vectors_have_the_size_of_the_database_column():
    assert len(FakeEmbedder().embed(["x"])[0]) == 1536


def test_vectorstore_keyword_search_and_filters():
    store = FakeVectorStore()
    store.upsert([VectorDoc("d:1:0", [1.0], {"text": "pump failure repair", "acl_role": "engineer"}),
                  VectorDoc("d:2:0", [1.0], {"text": "condenser coil", "acl_role": "lead"})])
    assert [h.id for h in store.search_keyword("pump failure")] == ["d:1:0"]
    assert store.search_keyword("pump", filters={"acl_role": "lead"}) == []
