"""Consent before a photo, erasing a person, and no contact details leaving for a model."""
from sqlalchemy import text

from app.core.redaction import RedactingLLM, redact_contact
from app.modules.privacy import erase
from app.providers.blobstore.fake import FakeBlobStore
from tests.integration.test_ticket_api import api  # noqa: F401  (the fixture)


def test_contact_details_are_redacted_but_codes_and_dates_stay():
    said = "Mail a.b@x.in or call +91 98765 43210 about E202, serial 64DV-0825, on 2026-12-18."
    assert redact_contact(said) == "Mail [email] or call [phone] about E202, serial 64DV-0825, on 2026-12-18."
    got = []

    class Model:
        def complete(self, messages, **_kw):
            got.extend(messages)

    RedactingLLM(Model()).complete([{"role": "user", "content": "a.b@x.in"}])
    assert got[0]["content"] == "[email]"


def test_erasing_a_person(api):  # noqa: F811
    _client, engine, _hdr = api
    blobs = FakeBlobStore()
    blobs.put("p/1", b"x")

    def sql(statement):
        with engine.begin() as c:
            result = c.execute(text(statement))
            return result.scalar() if result.returns_rows else None

    sql("INSERT INTO app.roles (role) VALUES ('lead') ON CONFLICT DO NOTHING")
    sql("INSERT INTO app.users (user_id, role, name, email, phone) "
        "VALUES ('u-z', 'lead', 'Zara Quill', 'zara@x.in', '9000000001')")
    sql("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, summary, status, priority) "
        "VALUES ('T-Z', 'c-1', 'a1', 'Zara Quill says ring 9000000001', 'new', 'medium')")
    sql("INSERT INTO app.uploads (upload_id, ticket_id, kind, blob_path, created_by) "
        "VALUES ('up-z', 'T-Z', 'fault', 'p/1', 'u-z')")

    preview = erase.erase(engine, "zara@x.in", confirm=False, blobs=blobs)
    assert preview["photos"] == 1 and sql("SELECT name FROM app.users WHERE user_id = 'u-z'") == "Zara Quill"
    assert blobs.get("p/1")

    erase.erase(engine, "zara@x.in", confirm=True, blobs=blobs)
    assert sql("SELECT summary FROM svc.tickets WHERE ticket_id = 'T-Z'") == "[erased] says ring [erased]"
    assert sql("SELECT count(*) FROM app.uploads") == 0 and not blobs.files
    left = sql("SELECT count(*) FROM app.audit_log WHERE before::text ~* 'zara|9000000001' "
               "OR after::text ~* 'zara|9000000001'")
    assert left == 0
