"""FSA-401: POST /uploads, GET /uploads/{id}, GET /uploads/{id}/link through the real app.

No database and no Azure: memory repository, fixture tickets (C7) and an in-memory blob store.
Fixture access: customer u-customer -> contact ct-1 -> customer c-1 -> ticket t-1.
                engineer u-engineer -> engineer e-1 -> work order wo-1 -> ticket t-2.
"""
import hashlib
import logging

import pytest
from fastapi.testclient import TestClient

from app.core import deps
from app.core.module_loader import API_PREFIX
from app.core.settings import Settings
from app.main import create_app
from app.modules.images.access import FixtureTicketDirectory
from app.modules.images.repository import MemoryUploadRepository
from app.modules.images.service import ImagesService, get_images_service
from app.providers import registry
from app.providers.blobstore.fake import FakeBlobStore
from tests.images.helpers import GPS_IFD, exif_with_gps, jpeg_bytes, open_image, png_bytes
from tests.support import make_config

URL = f"{API_PREFIX}/uploads"


class BrokenBlobStore(FakeBlobStore):
    def __init__(self, fail_put=False, fail_delete=False, fail_link=False):
        super().__init__()
        self.fail_put, self.fail_delete, self.fail_link = fail_put, fail_delete, fail_link

    def put(self, path, data, content_type="application/octet-stream"):
        if self.fail_put:
            raise ConnectionError("storage down")
        super().put(path, data, content_type)

    def delete(self, path):
        if self.fail_delete:
            raise ConnectionError("storage down")
        super().delete(path)

    def link(self, path, ttl_seconds):
        if self.fail_link:
            raise ConnectionError("storage down")
        return super().link(path, ttl_seconds)


class BrokenRepository(MemoryUploadRepository):
    def insert(self, record):
        raise RuntimeError("database down")


class Captured(logging.Handler):
    """The app's logging setup does not reach caplog, so listen on the service logger directly."""

    def __init__(self):
        super().__init__(logging.DEBUG)
        self.messages: list[str] = []

    def emit(self, record):
        self.messages.append(record.getMessage())


@pytest.fixture
def service_log():
    logger = logging.getLogger("app.modules.images.service")
    handler, level = Captured(), logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    yield handler
    logger.removeHandler(handler)
    logger.setLevel(level)


class Env:
    def __init__(self, blobs=None, repository=None, **config):
        deps.reset_deps()
        registry.reset_instances()
        self.blobs = blobs or FakeBlobStore()
        self.repository = repository or MemoryUploadRepository()
        self.config, _, _ = make_config(**config)
        self.service = ImagesService(self.repository, FixtureTicketDirectory(), self.blobs, self.config)
        app = create_app(settings=Settings(app_profile="dev"))
        app.dependency_overrides[get_images_service] = lambda: self.service
        self.client = TestClient(app)

    def auth(self, role):
        r = self.client.post(f"{API_PREFIX}/auth/dev-login", json={"role": role})
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    def upload(self, role="customer", ticket_id="t-1", data=None, name="repair.png", mime="image/png", **fields):
        files = {"file": (name, png_bytes() if data is None else data, mime)}
        fields.setdefault("consent", "true")
        return self.client.post(URL, headers=self.auth(role), data={"ticket_id": ticket_id, **fields}, files=files)


@pytest.fixture
def env():
    return Env()


# ---------- happy paths ----------
def test_png_upload_is_stored_as_clean_jpeg_under_the_ticket(env):
    original = png_bytes()
    r = env.upload(data=original, name="repair.png")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "stored" and body["ticket_id"] == "t-1" and body["kind"] == "customer"
    assert body["content_type"] == "image/jpeg" and body["original_content_type"] == "image/png"
    assert body["original_filename"] == "repair.png" and body["created_by"] == "u-customer"
    assert "blob_path" not in body and "url" not in body
    [(path, (stored, content_type))] = env.blobs.files.items()
    assert path == f"t-1/attachments/{body['upload_id']}.jpg" and content_type == "image/jpeg"
    assert open_image(stored).format == "JPEG"
    assert body["sha256"] == hashlib.sha256(stored).hexdigest()
    assert body["original_sha256"] == hashlib.sha256(original).hexdigest()
    assert body["size_bytes"] == len(stored) and body["original_size_bytes"] == len(original)


def test_jpeg_upload_by_engineer_drops_exif(env):
    original = jpeg_bytes(exif=exif_with_gps())
    r = env.upload(role="engineer", ticket_id="t-2", data=original, name="machine.jpeg", mime="image/jpeg",
                   kind="after", consent="true")
    assert r.status_code == 201, r.text
    assert r.json()["kind"] == "after" and r.json()["original_content_type"] == "image/jpeg"
    stored = env.blobs.files[f"t-2/attachments/{r.json()['upload_id']}.jpg"][0]
    assert stored != original
    image = open_image(stored)
    assert not image.getexif() and not image.getexif().get_ifd(GPS_IFD) and b"SecretCam" not in stored
    record = env.repository.get(r.json()["upload_id"])
    assert record.consent is True and record.blob_path.startswith("t-2/attachments/")


def test_metadata_row_matches_the_answer(env):
    body = env.upload().json()
    record = env.repository.get(body["upload_id"])
    assert record.view() == body
    assert (record.width, record.height) == (40, 20)


def test_client_content_type_and_filename_are_not_trusted(env):
    r = env.upload(data=png_bytes(), name="../../etc/passwd.exe", mime="application/x-msdownload")
    assert r.status_code == 201
    body = r.json()
    assert body["original_filename"] == "passwd.exe" and body["original_content_type"] == "image/png"
    [path] = env.blobs.files
    assert path == f"t-1/attachments/{body['upload_id']}.jpg"  # never the client's name


def test_two_uploads_never_collide(env):
    a, b = env.upload().json(), env.upload().json()
    assert a["upload_id"] != b["upload_id"] and len(env.blobs.files) == 2


# ---------- refusals ----------
@pytest.mark.parametrize("data,name,status", [
    (b"MZ\x90\x00" + b"\x00" * 200, "photo.png", 415),  # fake extension
    (b"GIF89a" + b"\x00" * 200, "anim.gif", 415),
    (b"\x89PNG\r\n\x1a\n" + b"junk" * 50, "broken.png", 422),
    (b"", "empty.png", 422),
])
def test_bad_files_are_refused_and_nothing_is_stored(env, data, name, status):
    r = env.upload(data=data, name=name)
    assert r.status_code == status, r.text
    assert r.headers["content-type"].startswith("application/problem+json")
    assert env.blobs.files == {} and env.repository.rows == {}


def test_oversized_file_is_refused():
    env = Env(images__max_upload_mb=1)
    big = b"\x89PNG\r\n\x1a\n" + b"\x00" * (1024 * 1024 + 10)
    r = env.upload(data=big)
    assert r.status_code == 413 and env.blobs.files == {}


def test_too_many_pixels_is_refused():
    env = Env(images__max_pixels=1_000_000)
    r = env.upload(data=png_bytes(size=(2000, 1000)))
    assert r.status_code == 422 and "pixels" in r.json()["detail"]


def test_missing_file_or_ticket(env):
    h = env.auth("customer")
    assert env.client.post(URL, headers=h, data={"ticket_id": "t-1"},
                           files={"other": ("x", b"y", "text/plain")}).status_code == 422
    assert env.client.post(URL, headers=h, files={"file": ("a.png", png_bytes(), "image/png")}).status_code == 422
    assert env.client.post(URL, headers=h, json={"ticket_id": "t-1"}).status_code == 415


@pytest.mark.parametrize("ticket_id,status", [("../t-1", 422), ("t 1", 422), ("t-404", 404)])
def test_bad_or_unknown_ticket(env, ticket_id, status):
    assert env.upload(ticket_id=ticket_id).status_code == status


def test_upload_to_someone_elses_ticket_is_refused(env):
    assert env.upload(role="customer", ticket_id="t-2").status_code == 403  # t-2 belongs to customer c-2
    assert env.upload(role="engineer", ticket_id="t-1").status_code == 403  # no work order for e-1 on t-1
    assert env.blobs.files == {}


def test_roles_and_kinds(env):
    assert env.upload(role="lead").status_code == 403         # contract: only customer and engineer upload
    assert env.client.post(URL, data={"ticket_id": "t-1"},
                           files={"file": ("a.png", png_bytes(), "image/png")}).status_code == 401
    assert env.upload(role="customer", kind="after").status_code == 422
    assert env.upload(role="engineer", ticket_id="t-2").json()["kind"] == "before"
    assert env.upload(role="customer", consent="maybe").status_code == 422


# ---------- failures and clean-up ----------
def test_blob_failure_creates_no_record():
    env = Env(blobs=BrokenBlobStore(fail_put=True))
    r = env.upload()
    assert r.status_code == 503 and "storage" in r.json()["detail"].lower()
    assert env.repository.rows == {}


def test_database_failure_deletes_the_blob():
    env = Env(repository=BrokenRepository())
    r = env.upload()
    assert r.status_code == 500 and "database down" not in r.text
    assert env.blobs.files == {}  # the orphan was removed


def test_failed_cleanup_is_logged_not_hidden(service_log):
    env = Env(blobs=BrokenBlobStore(fail_delete=True), repository=BrokenRepository())
    assert env.upload().status_code == 500
    [path] = env.blobs.files
    assert any("ORPHAN BLOB" in m and path in m for m in service_log.messages)


# ---------- reading ----------
def test_owner_gets_record_and_short_lived_link(env):
    up = env.upload().json()
    r = env.client.get(f"{URL}/{up['upload_id']}", headers=env.auth("customer"))
    assert r.status_code == 200 and r.json() == up
    link = env.client.get(f"{URL}/{up['upload_id']}/link", headers=env.auth("customer"))
    assert link.status_code == 200
    body = link.json()
    assert body["upload_id"] == up["upload_id"] and body["expires_in"] == 300
    assert body["url"].startswith(f"fake-blob://t-1/attachments/{up['upload_id']}.jpg") and "ttl=300" in body["url"]


def test_link_ttl_comes_from_config():
    env = Env(images__link_ttl_seconds=60)
    up = env.upload().json()
    assert env.client.get(f"{URL}/{up['upload_id']}/link", headers=env.auth("lead")).json()["expires_in"] == 60


def test_lead_can_read_any_ticket_but_others_cannot(env):
    up = env.upload().json()  # customer c-1, ticket t-1
    assert env.client.get(f"{URL}/{up['upload_id']}/link", headers=env.auth("lead")).status_code == 200
    assert env.client.get(f"{URL}/{up['upload_id']}/link", headers=env.auth("engineer")).status_code == 403
    assert env.client.get(f"{URL}/{up['upload_id']}", headers=env.auth("engineer")).status_code == 403
    assert env.client.get(f"{URL}/nope/link", headers=env.auth("lead")).status_code == 404
    assert env.client.get(f"{URL}/{up['upload_id']}/link").status_code == 401


def test_link_failure_is_502_and_the_url_is_never_logged(service_log):
    env = Env(blobs=BrokenBlobStore())
    up = env.upload().json()
    ok = env.client.get(f"{URL}/{up['upload_id']}/link", headers=env.auth("customer")).json()
    assert any("read link issued" in m for m in service_log.messages)  # the handler does see the logs
    assert not any(ok["url"] in m or "fake-blob://" in m for m in service_log.messages)
    env.blobs.fail_link = True
    assert env.client.get(f"{URL}/{up['upload_id']}/link", headers=env.auth("customer")).status_code == 502


# ---------- size cap while the body streams in ----------
def _streaming_request(chunks, headers=()):
    from starlette.requests import Request

    pending = list(chunks)

    async def receive():
        body = pending.pop(0) if pending else b""
        return {"type": "http.request", "body": body, "more_body": bool(pending)}

    scope = {"type": "http", "method": "POST", "path": URL, "headers": list(headers), "query_string": b""}
    return Request(scope, receive)


def test_body_without_content_length_is_cut_off_at_the_cap():
    import asyncio

    from fastapi import HTTPException

    from app.modules.images.router import _capped_request

    boundary = b"XyZ"
    head = (b"--XyZ\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.png\"\r\n"
            b"Content-Type: image/png\r\n\r\n")
    chunks = [head] + [b"\x00" * 4096] * 10 + [b"\r\n--XyZ--\r\n"]
    request = _streaming_request(chunks, [(b"content-type", b"multipart/form-data; boundary=" + boundary)])
    async def parse():
        return await _capped_request(request, 10_000).form()

    with pytest.raises(HTTPException) as err:
        asyncio.run(parse())
    assert err.value.status_code == 413


def test_declared_length_over_the_cap_is_refused_before_reading():
    from fastapi import HTTPException

    from app.modules.images.router import _capped_request

    request = _streaming_request([b""], [(b"content-length", b"999999")])
    with pytest.raises(HTTPException) as err:
        _capped_request(request, 10_000)
    assert err.value.status_code == 413


def test_huge_request_gets_413_from_the_api():
    env = Env(images__max_upload_mb=1)
    r = env.upload(data=b"\x89PNG\r\n\x1a\n" + b"\x00" * (3 * 1024 * 1024))
    assert r.status_code == 413 and r.headers["content-type"].startswith("application/problem+json")