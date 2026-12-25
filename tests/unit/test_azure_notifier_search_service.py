"""The Azure notifier (email), the Azure AI Search vector store and the Azure service system, with no network."""
import base64
import json
from datetime import UTC, datetime

import httpx
import pytest

from app.providers.notifier import azure as notifier
from app.providers.notifier.interface import NotificationMessage
from app.providers.vectorstore import azure as search
from app.providers.vectorstore.interface import VectorDoc

KEY = base64.b64encode(b"not-a-real-key").decode()


# ---------- notifier ----------
def test_the_connection_string_is_split_and_a_broken_one_is_refused():
    assert notifier.parse_connection_string(f"endpoint=https://x.communication.azure.com/;accesskey={KEY}") == (
        "https://x.communication.azure.com", KEY)
    with pytest.raises(RuntimeError):
        notifier.parse_connection_string("endpoint=https://x.communication.azure.com/")


def test_the_request_is_signed_the_way_azure_communication_services_asks():
    head = notifier.sign("POST", "https://x.communication.azure.com/emails:send?api-version=2023-03-31", b"{}", KEY,
                         datetime(2026, 12, 25, 10, 0, tzinfo=UTC))
    assert head["x-ms-date"] == "Fri, 25 Dec 2026 10:00:00 GMT"
    assert head["Authorization"].startswith("HMAC-SHA256 SignedHeaders=x-ms-date;host;x-ms-content-sha256&Signature=")
    assert head["x-ms-content-sha256"] == base64.b64encode(__import__("hashlib").sha256(b"{}").digest()).decode()


class Engine:  # the one query the notifier makes: the user's email address
    def __init__(self, address):
        self.address = address

    def connect(self):
        address = self.address

        class Conn:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def execute(self, *a, **k):
                return type("R", (), {"scalar": lambda self: address})()
        return Conn()


def test_a_notification_is_sent_as_an_email_to_the_users_address():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"], seen["body"], seen["auth"] = str(request.url), json.loads(request.content), request.headers["authorization"]
        return httpx.Response(202, json={"id": "op-1"})

    mail = notifier.AzureEmailNotifier(httpx.Client(transport=httpx.MockTransport(handler)),
                                       "https://x.communication.azure.com", KEY, "donotreply@example.invalid", Engine("ann@example.invalid"))
    mail.send(NotificationMessage("u-1", "ticket_done", "Ticket t-1 is done."))
    assert seen["url"].endswith("/emails:send?api-version=2023-03-31") and seen["auth"].startswith("HMAC-SHA256")
    assert seen["body"]["recipients"]["to"] == [{"address": "ann@example.invalid"}]
    assert seen["body"]["senderAddress"] == "donotreply@example.invalid"
    assert seen["body"]["content"] == {"subject": "FieldServe: ticket done", "plainText": "Ticket t-1 is done."}


def test_a_user_without_an_email_is_skipped_and_a_failing_service_never_raises():
    calls = []
    mail = notifier.AzureEmailNotifier(
        httpx.Client(transport=httpx.MockTransport(lambda r: calls.append(r) or httpx.Response(500))),
        "https://x.communication.azure.com", KEY, "s@example.invalid", Engine(None))
    mail.send(NotificationMessage("u-1", "ticket_done", "x"))
    assert calls == []
    mail.engine = Engine("ann@example.invalid")
    mail.send(NotificationMessage("u-1", "ticket_done", "x"))  # the service answers 500: logged, not raised
    assert len(calls) == 1


def test_missing_settings_say_which_names_to_set(monkeypatch):
    monkeypatch.delenv("AZURE_COMMUNICATION_CONNECTION_STRING", raising=False)
    with pytest.raises(RuntimeError, match="AZURE_COMMUNICATION_CONNECTION_STRING"):
        notifier.create()


# ---------- vector store ----------
def store(handler):
    return search.AzureSearchStore(httpx.Client(transport=httpx.MockTransport(handler)), "https://s.search.windows.net", "k", "idx")


def test_documents_are_uploaded_in_batches_with_their_fields():
    sent = []
    s = store(lambda r: sent.append((r.url.path, json.loads(r.content))) or httpx.Response(200, json={"value": []}))
    s.upsert([VectorDoc("d:1:0", [0.1] * 1536, {"text": "Check the fuse", "doc_id": "d", "acl_role": "engineer", "ignored": 1})])
    path, body = sent[0]
    assert path == "/indexes/idx/docs/index"
    assert body["value"][0]["@search.action"] == "mergeOrUpload" and body["value"][0]["doc_id"] == "d"
    assert "ignored" not in body["value"][0]
    with pytest.raises(ValueError):
        s.upsert([VectorDoc("x", [0.1] * 3, {})])


def test_vector_and_keyword_search_return_hits_and_apply_filters():
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"value": [{"id": "d:1:0", "@search.score": 0.9, "text": "Check the fuse", "doc_id": "d"}]})

    s = store(handler)
    hits = s.search([0.2] * 1536, 3, {"acl_role": "engineer", "product_id": "O'Neil"})
    assert hits[0].id == "d:1:0" and hits[0].score == 0.9 and hits[0].fields["text"] == "Check the fuse"
    assert seen[0]["vectorQueries"][0]["k"] == 3 and seen[0]["filter"] == "acl_role eq 'engineer' and product_id eq 'O''Neil'"
    s.search_keyword("fuse", 2)
    assert seen[1]["search"] == "fuse" and "filter" not in seen[1]
    with pytest.raises(ValueError):
        s.search([0.2] * 1536, 3, {"password": "x"})


def test_delete_and_index_creation_use_the_documented_calls():
    sent = []
    s = store(lambda r: sent.append((r.method, r.url.path, json.loads(r.content))) or httpx.Response(200, json={}))
    s.delete(["a", "b"])
    s.ensure_index()
    assert sent[0][2]["value"] == [{"@search.action": "delete", "id": "a"}, {"@search.action": "delete", "id": "b"}]
    assert sent[1][0] == "PUT" and sent[1][1] == "/indexes/idx"
    assert any(f["name"] == "vector" and f["dimensions"] == 1536 for f in sent[1][2]["fields"])


def test_a_search_failure_is_raised_so_the_caller_can_fall_back():
    s = store(lambda r: httpx.Response(503))
    with pytest.raises(httpx.HTTPStatusError):
        s.search([0.1] * 1536)
