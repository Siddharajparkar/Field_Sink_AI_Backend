"""Photo flags and what a job needs before it can be finished."""
import io
from datetime import UTC, datetime

from PIL import Image
from sqlalchemy import text

from app.core.deps import get_engine
from app.modules.images import checks
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_copilot_api import as_engineer
from tests.integration.test_end_to_end import API, one, raise_ticket, work_the_queue, world  # noqa: F401


def jpeg(image, **exif):
    data = io.BytesIO()
    tags = Image.Exif()
    for key, value in exif.items():
        tags[{"software": 0x0131, "taken": 0x0132}[key]] = value
    image.save(data, format="JPEG", exif=tags)
    return data.getvalue()


def detailed():
    image = Image.new("RGB", (256, 256))
    image.putdata([(255, 255, 255) if (x // 7 + y // 5) % 2 else (0, 0, 0) for y in range(256) for x in range(256)])
    return image


def test_what_is_flagged():
    now = datetime(2026, 12, 18, tzinfo=UTC)
    assert checks.inspect(jpeg(detailed()), now)[1] == []
    assert checks.inspect(jpeg(Image.new("RGB", (256, 256), "grey")), now)[1] == ["blurry or blank"]
    flags = checks.inspect(jpeg(detailed(), software="Adobe Photoshop", taken="2026:01:01 10:00:00"), now)[1]
    assert flags == ["edited with a photo program", "taken long before it was sent"]
    blocks = Image.new("L", (9, 8))
    blocks.putdata([(x * 53 + y * 31) % 255 for y in range(8) for x in range(9)])
    big = blocks.resize((360, 320), Image.Resampling.NEAREST)
    assert checks._close(checks.perceptual_hash(big), checks.perceptual_hash(big.resize((180, 160))))


def test_a_job_needs_an_after_photo_and_the_right_machine(world):  # noqa: F811
    client, admin = world
    raise_ticket(client, "The chiller is not cooling")
    work_the_queue()
    eng = as_engineer(client, admin)
    wo = one(admin, "SELECT wo_id FROM svc.work_orders")
    offer = one(admin, "SELECT offer_id FROM app.offers")
    head = lambda key: {**eng, "Idempotency-Key": key}
    assert client.post(f"{API}/engineer/offers/{offer}/accept", headers=head("a")).status_code < 300
    assert client.post(f"{API}/engineer/jobs/{wo}/start", headers=head("b")).status_code < 300

    refused = client.post(f"{API}/jobs/{wo}/request-review", headers=head("c"))
    assert refused.status_code == 409 and "after photo" in refused.json()["detail"], refused.text
    wrong = client.post(f"{API}/jobs/{wo}/verify-asset", headers=head("d"), json={"code": "not-this-one"})
    assert wrong.status_code == 409
    serial = one(admin, "SELECT serial_no FROM svc.assets a JOIN svc.tickets t USING (asset_id)")
    assert client.post(f"{API}/jobs/{wo}/verify-asset", headers=head("e"), json={"code": serial}).status_code == 200

    ticket = one(admin, "SELECT ticket_id FROM svc.tickets")
    sent = client.post(f"{API}/uploads", headers=head("f"), data={"ticket_id": ticket, "kind": "after", "consent": "true"},
                       files={"file": ("after.jpg", jpeg(Image.new("RGB", (64, 64), "grey")), "image/jpeg")})
    assert sent.status_code == 201, sent.text
    assert one(admin, "SELECT trust FROM app.uploads") == "flagged"
    assert one(admin, "SELECT count(*) FROM svc.ticket_events WHERE type = 'proof.flag'") == 2


def test_a_reused_or_far_away_photo_is_flagged(world):  # noqa: F811
    client, admin = world
    first = raise_ticket(client, "The chiller is not cooling")
    with admin.begin() as c:
        c.execute(text("UPDATE svc.sites SET lat = 19.07, lon = 72.87"))
        c.execute(text("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status, priority, summary) "
                       "SELECT 't-other', customer_id, asset_id, status, priority, summary FROM svc.tickets"))
        for upload, ticket in (("u-one", first), ("u-two", "t-other")):
            c.execute(text("INSERT INTO app.uploads (upload_id, ticket_id, kind, status, blob_path, original_sha256) "
                           "VALUES (:u, :t, 'after', 'stored', :u, 'same-file')"), {"u": upload, "t": ticket})
    photo = jpeg(detailed())
    assert checks.record(get_engine(), "u-one", first, photo, (19.0701, 72.8701)) == ["already used on another ticket"]
    assert "taken far from the site" in checks.record(get_engine(), "u-two", "t-other", photo, (28.61, 77.20))
