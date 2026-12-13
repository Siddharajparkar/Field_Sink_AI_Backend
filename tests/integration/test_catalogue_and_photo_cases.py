"""Tasks 698 (catalogue from the database) and 643 (photo cases) on a real PostgreSQL."""
from app.db.rls import RlsContext
from app.modules.core import catalogue
from app.modules.learning import image_cases
from app.modules.learning import service as learning
from app.providers.blobstore.fake import FakeBlobStore
from tests.integration.test_learning_loop import EMBED, close_work_order, db  # noqa: F401
from tests.integration.test_retrieval_hybrid import CUSTOMER, ENGINEER, LEAD


def test_a_new_product_and_code_appear_without_a_code_change(db):  # noqa: F811
    engine, _, _ = db
    assert catalogue.known_codes(engine, ["E777"]) == set()
    new = {"products": [{"model_id": "m9", "name": "Scanner 9"}],
           "codes": [{"model_id": "m9", "code": "e777", "title": "New fault"}], "tags": ["High-Voltage"]}
    added = catalogue.register(engine, **new)
    assert (added["products"], added["fault_codes"], added["safety_tags"], added["refused"]) == (1, 1, 1, [])
    assert catalogue.known_codes(engine, ["e777", "E000"]) == {"E777"}
    assert catalogue.known_codes(engine, ["E777"], "m1") == set()  # it belongs to another model
    assert [c["code"] for c in catalogue.fault_codes(engine, "m9")] == ["E777"]
    assert "high-voltage" in catalogue.safety_tags(engine)
    again = catalogue.register(engine, **new)
    assert (again["products"], again["fault_codes"], again["safety_tags"]) == (0, 0, 0)


def test_registering_never_changes_what_is_there_and_refuses_bad_entries(db):  # noqa: F811
    engine, _, _ = db
    added = catalogue.register(engine, products=[{"model_id": "m1", "name": "Renamed"}, {"model_id": "bad id"}],
                               codes=[{"model_id": "m1", "code": "E126", "severity": "low"},
                                      {"model_id": "nope", "code": "E1"}, {"model_id": "m1", "code": "DROP"}])
    assert added["products"] == 0 and added["fault_codes"] == 0 and len(added["refused"]) == 3
    assert {p["name"] for p in catalogue.products(engine)} == {"Scanner 1"}


def add_photo(admin, n, ticket="t1", consent=True, status="accepted", caption="Burnt connector J4 on the belt board"):
    admin.execute("INSERT INTO app.uploads (upload_id, ticket_id, kind, blob_path, caption, status, consent) "
                  "VALUES (%s,%s,'after',%s,%s,%s,%s)",
                  (f"up{n}", ticket, f"tickets/{ticket}/up{n}", caption, status, consent))


def test_photo_cases_are_indexed_only_with_consented_accepted_photos(db):  # noqa: F811
    engine, ingest, admin = db
    case_id = learning.learn_from_work_order(engine, close_work_order(admin, 1), EMBED).case_id
    learning.set_status(engine, case_id, "active")
    add_photo(admin, 2, consent=False)
    add_photo(admin, 3, status="pending")
    assert image_cases.publish_image_case(engine, ingest, case_id, EMBED) is None

    add_photo(admin, 1, caption="Burnt connector J4, shown by Asha Verma")
    blob = FakeBlobStore()
    blob.put("tickets/t1/up1", b"x", "image/jpeg")
    learning.publish_case(engine, ingest, case_id, EMBED)  # publishes the photo entry too
    text = admin.execute("SELECT chunk_text FROM kb.chunks WHERE chunk_id = %s", (f"img-{case_id}:photo:0",)).fetchone()[0]
    assert "Burnt connector" in text and "Asha" not in text and "tickets/" not in text

    lead = image_cases.similar_photo_cases(engine, LEAD, "burnt connector", EMBED, blob)
    assert lead[0]["case_id"] == case_id and [p["upload_id"] for p in lead[0]["photos"]] == ["up1"]
    stranger = RlsContext(role="engineer", user_id="u9", engineer_id="e9")  # not assigned to that ticket
    other = image_cases.similar_photo_cases(engine, stranger, "burnt connector", EMBED, blob)
    assert other[0]["case_id"] == case_id and other[0]["photos"] == []
    assert image_cases.similar_photo_cases(engine, CUSTOMER, "burnt connector", EMBED, blob) == []
    assert image_cases.similar_photo_cases(engine, ENGINEER, "burnt connector", EMBED, blob)[0]["photos"]  # e1 did the job

    learning.unpublish_case(engine, ingest, case_id)
    assert image_cases.similar_photo_cases(engine, LEAD, "burnt connector", EMBED, blob) == []
