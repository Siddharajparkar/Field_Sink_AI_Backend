"""FSA-401 on a migrated scratch Postgres: app.uploads columns from migration 0006, the Postgres repository,
the ticket access rules on svc/app rows, and blob clean-up when the real INSERT fails."""
import psycopg
import pytest
from sqlalchemy import event, text

from app.db.session import make_engine
from app.modules.images.access import PgTicketDirectory, Viewer, can_access_ticket, ticket_exists
from app.modules.images.repository import PgUploadRepository
from app.modules.images.service import ImagesService, UploadError
from app.providers.blobstore.fake import FakeBlobStore
from tests.images.helpers import png_bytes
from tests.integration.test_database import init_roles
from tests.support import make_config, run_alembic

ROWS = [
    "INSERT INTO svc.product_models (model_id, name) VALUES ('m-1', 'Chiller X')",
    "INSERT INTO svc.customers (customer_id, name) VALUES ('c-1', 'Acme'), ('c-2', 'Other')",
    "INSERT INTO svc.sites (site_id, customer_id) VALUES ('s-1', 'c-1'), ('s-2', 'c-2')",
    ("INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a-1', 's-1', 'm-1', 'SN1'), "
     "('a-2', 's-2', 'm-1', 'SN2')"),
    "INSERT INTO svc.customer_contacts (contact_id, customer_id) VALUES ('ct-1', 'c-1')",
    "INSERT INTO svc.depots (depot_id) VALUES ('d-1')",
    "INSERT INTO svc.engineers (engineer_id, depot_id, name) VALUES ('e-1', 'd-1', 'Eng')",
    ("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status) VALUES ('TKT-1', 'c-1', 'a-1', 'new'), "
     "('TKT-2', 'c-2', 'a-2', 'new')"),
    "INSERT INTO svc.work_orders (wo_id, ticket_id, engineer_id, status) VALUES ('WO-1', 'TKT-2', 'e-1', 'assigned')",
    "INSERT INTO app.roles (role) VALUES ('customer'), ('engineer'), ('lead')",
    ("INSERT INTO app.users (user_id, role, name, contact_id, engineer_id, active) VALUES "
     "('u-cust', 'customer', 'C', 'ct-1', NULL, true), ('u-eng', 'engineer', 'E', NULL, 'e-1', true), "
     "('u-off', 'customer', 'Gone', 'ct-1', NULL, false)"),
]


@pytest.fixture
def engine(scratch_db):
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS app")
    init_roles(scratch_db)  # migration 0004 names the database logins
    result = run_alembic(scratch_db, "upgrade", "head")
    assert result.returncode == 0, result.stderr
    eng = make_engine(scratch_db)
    with eng.begin() as conn:
        for sql in ROWS:
            conn.execute(text(sql))
    yield eng
    eng.dispose()


def service(engine, blobs=None):
    config, _, _ = make_config()
    return ImagesService(PgUploadRepository(engine), PgTicketDirectory(engine), blobs or FakeBlobStore(), config)


def test_access_rules_on_postgres(engine):
    d = PgTicketDirectory(engine)
    assert ticket_exists(d, "TKT-1") and not ticket_exists(d, "TKT-9")
    assert can_access_ticket(d, Viewer("u-cust", "customer"), "TKT-1")
    assert not can_access_ticket(d, Viewer("u-cust", "customer"), "TKT-2")
    assert can_access_ticket(d, Viewer("u-eng", "engineer"), "TKT-2")
    assert not can_access_ticket(d, Viewer("u-eng", "engineer"), "TKT-1")
    assert not can_access_ticket(d, Viewer("u-off", "customer"), "TKT-1")  # inactive user
    assert can_access_ticket(d, Viewer("anyone", "lead"), "TKT-2")


def test_upload_row_is_saved_with_hashes_and_read_back(engine):
    svc = service(engine)
    record = svc.create_upload(Viewer("u-cust", "customer"), ticket_id="TKT-1", data=png_bytes(), filename="a.png")
    with engine.connect() as conn:
        row = conn.execute(text("SELECT * FROM app.uploads")).mappings().one()
    assert row["blob_path"] == f"TKT-1/attachments/{record.upload_id}.jpg"
    assert row["status"] == "stored" and row["content_type"] == "image/jpeg"
    assert len(row["sha256"]) == 64 and len(row["original_sha256"]) == 64 and row["sha256"] != row["original_sha256"]
    assert row["created_by"] == "u-cust" and row["created_at"] is not None
    assert svc.get_upload(Viewer("u-cust", "customer"), record.upload_id) == record
    with pytest.raises(UploadError) as err:
        svc.get_upload(Viewer("u-eng", "engineer"), record.upload_id)
    assert err.value.status == 403


def test_real_insert_failure_removes_the_blob(engine):
    blobs = FakeBlobStore()
    svc = service(engine, blobs)
    svc.kind_for = lambda viewer, kind: "customer"  # let a lead through the role step for this test only
    # created_by has a foreign key to app.users: an unknown user makes the INSERT fail AFTER the Blob write
    with pytest.raises(UploadError) as err:
        svc.create_upload(Viewer("ghost", "lead"), ticket_id="TKT-1", data=png_bytes(), filename=None)
    assert err.value.status == 500 and blobs.files == {}
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM app.uploads")).scalar() == 0


def test_upload_migration_goes_down_and_up(engine, scratch_db):
    assert run_alembic(scratch_db, "downgrade", "0005").returncode == 0
    with engine.connect() as conn:
        cols = set(conn.execute(text("SELECT column_name FROM information_schema.columns "
                                     "WHERE table_schema='app' AND table_name='uploads'")).scalars())
    assert "original_sha256" not in cols and "sha256" in cols
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0


def test_uploads_work_under_the_restricted_api_login(engine, scratch_db):
    """The API connects as `app`, which row-level security applies to; the tests' own login skips it."""
    restricted = make_engine(scratch_db)
    event.listen(restricted, "connect", lambda raw, _: (raw.execute("SET ROLE app"), raw.commit()))
    try:
        svc = service(restricted, FakeBlobStore())
        record = svc.create_upload(Viewer("u-cust", "customer"), ticket_id="TKT-1", data=png_bytes(), filename=None)
        assert svc.get_upload(Viewer("u-cust", "customer"), record.upload_id).ticket_id == "TKT-1"
    finally:
        restricted.dispose()

