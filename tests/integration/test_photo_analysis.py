"""A photo is checked when it is uploaded, read once in the background, and then used: stored, shown, and given to triage."""

from PIL import Image
from sqlalchemy import text

from app.core.deps import get_config_service
from app.core.settings import get_settings
from app.modules.agents.graphs.copilot import vision
from app.modules.images import analysis
from app.providers import registry
from app.providers.guard.interface import GuardResult
from app.providers.vision.fake import FakeVision
from app.providers.vision.interface import PhotoReading
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_end_to_end import (  # noqa: F401
    API,
    CUSTOMER,
    auth,
    login,
    one,
    raise_ticket,
    work_the_queue,
    world,
)
from tests.integration.test_photo_proof import detailed, jpeg


def upload(client, ticket, picture=None):
    head = auth(login(client, **CUSTOMER))
    return client.post(f"{API}/uploads", headers={**head, "Idempotency-Key": "p" + str(id(picture))},
                       data={"ticket_id": ticket, "kind": "customer", "consent": "true"},
                       files={"file": ("fault.jpg", picture or jpeg(detailed()), "image/jpeg")}), head


def read_with(monkeypatch, reading, name="reader"):
    fake = FakeVision(reading)
    registry.register("vision", name, lambda: fake, is_fake=True)
    monkeypatch.setitem(get_settings().adapters, "vision", name)
    return fake


def test_a_photo_is_read_once_kept_and_shown(world, monkeypatch):  # noqa: F811
    client, admin = world
    ticket = raise_ticket(client, "The chiller is not cooling")
    fake = read_with(monkeypatch, PhotoReading(("E101", "E999"), "Chiller X", "ERROR E101 E999",
                                               "A screen showing an error code", ("screen", "text")))
    sent, head = upload(client, ticket)
    assert sent.status_code == 201, sent.text
    work_the_queue()
    row = admin.connect().execute(text("SELECT * FROM app.upload_analysis")).mappings().one()
    assert row["status"] == "read" and row["adapter"] == "reader" and row["quality"] == "ok"
    assert row["error_codes"] == ["E101"]  # the catalogue has it
    assert row["unknown_codes"] == ["E999"]  # it does not: kept apart, never used
    assert row["model_matches"] is True and row["caption"].startswith("A screen")
    assert one(admin, "SELECT count(*) FROM svc.ticket_events WHERE type = 'photo.read'") == 1
    assert one(admin, "SELECT count(*) FROM app.agent_runs WHERE graph = 'photo_read'") == 1  # the call is counted

    from app.core import deps
    from app.jobs.runner import enqueue
    enqueue(deps.get_engine(), "analyse_upload", {"upload_id": row["upload_id"]})
    work_the_queue()
    assert fake.calls == 1  # the service is not asked again for a photo already read

    mine = client.get(f"{API}/tickets/{ticket}/photo-findings", headers=head).json()["items"][0]
    assert mine["error_codes"] == ["E101"] and "text" not in mine and "adapter" not in mine  # a customer sees no raw text
    assert analysis.photo_words(analysis.findings(deps.get_engine(), ticket)) == ["A screen showing an error code Error code E101"]

    said = client.post(f"{API}/uploads/{row['upload_id']}/reading", json={"confirmed": False},
                       headers={**head, "Idempotency-Key": "no"})
    assert said.status_code == 200
    assert analysis.photo_words(analysis.findings(deps.get_engine(), ticket)) == []  # "no, that is not my machine's screen"


def test_a_dark_photo_and_the_wrong_model_are_noticed(world, monkeypatch):  # noqa: F811
    client, admin = world
    ticket = raise_ticket(client, "The chiller is not cooling")
    read_with(monkeypatch, PhotoReading((), "Other Model 77", "Model: Other Model 77"))
    upload(client, ticket, jpeg(Image.new("RGB", (256, 256), (5, 5, 5))))
    work_the_queue()
    row = admin.connect().execute(text("SELECT quality, model_matches FROM app.upload_analysis")).one()
    assert row.quality == "dark" and row.model_matches is False
    assert one(admin, "SELECT count(*) FROM svc.ticket_events WHERE type = 'proof.flag' AND payload->>'note' LIKE '%Other Model 77%'") == 1


def test_when_the_vision_service_is_down_the_chat_model_reads_the_photo(world, monkeypatch):  # noqa: F811
    client, admin = world
    ticket = raise_ticket(client, "The chiller is not cooling")

    class Down:
        def read(self, image, content_type):
            raise RuntimeError("Azure AI Vision: ConnectError")

    registry.register("vision", "down", lambda: Down(), is_fake=True)
    monkeypatch.setitem(get_settings().adapters, "vision", "down")
    monkeypatch.setattr(vision, "LlmVision", lambda llm: FakeVision(PhotoReading(("E101",), None, "E101 on screen")))
    upload(client, ticket)
    work_the_queue()
    row = admin.connect().execute(text("SELECT adapter, status, error_codes FROM app.upload_analysis")).one()
    assert (row.adapter, row.status, row.error_codes) == ("llm", "read", ["E101"])

    get_config_service().set("vision.fallback", False, "test", "test")  # without the fallback the photo is saved as failed
    upload(client, ticket, jpeg(Image.new("RGB", (200, 200), "grey")))
    work_the_queue()
    assert one(admin, "SELECT count(*) FROM app.upload_analysis WHERE status = 'failed'") == 1


def test_an_unsafe_photo_is_refused_and_nothing_is_stored(world, monkeypatch):  # noqa: F811
    client, admin = world
    ticket = raise_ticket(client, "The chiller is not cooling")

    class Strict:
        def check_image(self, image):
            return GuardResult(False, ["Violence severity 6"])

    registry.register("guard", "strict", lambda: Strict(), is_fake=True)
    monkeypatch.setitem(get_settings().adapters, "guard", "strict")
    sent, _ = upload(client, ticket)
    assert sent.status_code == 422 and "cannot be accepted" in sent.json()["detail"]
    assert one(admin, "SELECT count(*) FROM app.uploads") == 0

    class Down:
        def check_image(self, image):
            return GuardResult(False, ["guard unavailable: ConnectError"])

    registry.register("guard", "down", lambda: Down(), is_fake=True)
    monkeypatch.setitem(get_settings().adapters, "guard", "down")
    assert upload(client, ticket)[0].status_code == 503  # fails closed: try again
