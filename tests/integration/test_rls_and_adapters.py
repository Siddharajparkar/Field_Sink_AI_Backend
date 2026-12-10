"""Row-level security (migration 0004), the pgvector adapter and the in-app notifier, on a migrated scratch database."""
import psycopg
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.db.rls import RlsContext, rls_transaction
from app.db.session import make_engine
from app.providers.embedder.fake import FakeEmbedder
from app.providers.notifier.inapp import InAppNotifier
from app.providers.notifier.interface import NotificationMessage
from app.providers.vectorstore.interface import VectorDoc
from app.providers.vectorstore.pgvector import PgVectorStore
from tests.integration.test_database import init_roles
from tests.support import database_url_for_role, run_alembic


@pytest.fixture
def db(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    yield scratch_db


@pytest.fixture
def seeded(db):
    with psycopg.connect(db, autocommit=True) as conn:  # the admin login bypasses the policies
        for sql in [
            "INSERT INTO svc.product_models (model_id, name) VALUES ('m1', 'M1')",
            "INSERT INTO svc.customers (customer_id, name) VALUES ('c1', 'One'), ('c2', 'Two')",
            "INSERT INTO svc.sites (site_id, customer_id) VALUES ('s1', 'c1'), ('s2', 'c2')",
            "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','sn1'), ('a2','s2','m1','sn2')",
            "INSERT INTO svc.depots (depot_id, city) VALUES ('d1', 'Pune')",
            "INSERT INTO svc.engineers (engineer_id, depot_id, name) VALUES ('e1', 'd1', 'Eng')",
            "INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status) VALUES ('t1','c1','a1','new'), ('t2','c2','a2','new')",
            "INSERT INTO svc.work_orders (wo_id, ticket_id, engineer_id, status) VALUES ('wo2', 't2', 'e1', 'new')",
            "INSERT INTO app.roles (role) VALUES ('customer'), ('lead')",
            "INSERT INTO app.users (user_id, role, name) VALUES ('u1', 'customer', 'A'), ('u2', 'customer', 'B')",
            "INSERT INTO app.chat_threads (thread_id, user_id) VALUES ('th1', 'u1'), ('th2', 'u2')",
            "INSERT INTO app.chat_messages (message_id, thread_id, role, text) VALUES ('m1', 'th1', 'user', 'hi'), ('m2', 'th2', 'user', 'yo')",
            "INSERT INTO app.uploads (upload_id, ticket_id, kind, created_by) VALUES ('up1', 't1', 'customer', 'u1'), ('up2', 't2', 'customer', 'u2')",
            "INSERT INTO app.location_access_log (log_id, upload_id, viewer_id) VALUES ('l1', 'up1', 'u-lead')",
        ]:
            conn.execute(sql)
    engine = make_engine(database_url_for_role(db, "app"))
    yield engine
    engine.dispose()


def ids(engine, ctx, sql):
    with rls_transaction(engine, ctx) as conn:
        return sorted(r[0] for r in conn.execute(text(sql)))


def test_no_context_shows_nothing(seeded):
    for table in ("svc.tickets", "app.chat_threads", "app.chat_messages", "app.uploads", "app.location_access_log"):
        with seeded.connect() as conn:  # no set_config at all: fail closed
            assert conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0, table


def test_customers_see_only_their_own_rows(seeded):
    c1 = RlsContext(role="customer", user_id="u1", customer_id="c1")
    c2 = RlsContext(role="customer", user_id="u2", customer_id="c2")
    assert ids(seeded, c1, "SELECT ticket_id FROM svc.tickets") == ["t1"]
    assert ids(seeded, c2, "SELECT ticket_id FROM svc.tickets") == ["t2"]
    assert ids(seeded, c1, "SELECT thread_id FROM app.chat_threads") == ["th1"]
    assert ids(seeded, c1, "SELECT message_id FROM app.chat_messages") == ["m1"]  # through the thread
    assert ids(seeded, c1, "SELECT upload_id FROM app.uploads") == ["up1"]
    assert ids(seeded, c2, "SELECT log_id FROM app.location_access_log") == []  # location log: staff only


def test_engineer_sees_only_assigned_tickets_and_their_photos(seeded):
    eng = RlsContext(role="engineer", user_id="u-eng", engineer_id="e1")
    assert ids(seeded, eng, "SELECT ticket_id FROM svc.tickets") == ["t2"]
    assert ids(seeded, eng, "SELECT upload_id FROM app.uploads") == ["up2"]
    assert ids(seeded, RlsContext(role="engineer", engineer_id="e-other"), "SELECT ticket_id FROM svc.tickets") == []


def test_lead_admin_and_system_see_everything(seeded):
    for role in ("lead", "admin", "system"):
        ctx = RlsContext(role=role, user_id="x")
        assert ids(seeded, ctx, "SELECT ticket_id FROM svc.tickets") == ["t1", "t2"], role
        assert ids(seeded, ctx, "SELECT log_id FROM app.location_access_log") == ["l1"], role
    assert ids(seeded, RlsContext.system(), "SELECT upload_id FROM app.uploads") == ["up1", "up2"]


def test_a_customer_cannot_write_into_another_customers_account(seeded):
    c1 = RlsContext(role="customer", user_id="u1", customer_id="c1")
    with pytest.raises(DBAPIError), rls_transaction(seeded, c1) as conn:
        conn.execute(text("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status) "
                          "VALUES ('t9', 'c2', 'a2', 'new')"))
    with rls_transaction(seeded, c1) as conn:  # their own account is fine
        conn.execute(text("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status) "
                          "VALUES ('t8', 'c1', 'a1', 'new')"))
    assert ids(seeded, c1, "SELECT ticket_id FROM svc.tickets") == ["t1", "t8"]


def test_the_context_does_not_leak_to_the_next_transaction(seeded):
    lead = RlsContext(role="lead", user_id="x")
    assert len(ids(seeded, lead, "SELECT ticket_id FROM svc.tickets")) == 2
    with seeded.connect() as conn:  # a later request with no context sees nothing
        assert conn.execute(text("SELECT count(*) FROM svc.tickets")).scalar_one() == 0


def test_migrations_0003_and_0004_go_down_and_up(db):
    assert run_alembic(db, "downgrade", "0002").returncode == 0
    with psycopg.connect(db) as conn:
        assert conn.execute("SELECT to_regclass('app.otp_challenges')").fetchone()[0] is not None
        assert conn.execute("SELECT relrowsecurity FROM pg_class WHERE oid = 'svc.tickets'::regclass").fetchone()[0] is False
    assert run_alembic(db, "upgrade", "head").returncode == 0
    with psycopg.connect(db) as conn:
        assert conn.execute("SELECT to_regclass('app.otp_challenges')").fetchone()[0] is None
        assert conn.execute("SELECT relrowsecurity FROM pg_class WHERE oid = 'svc.tickets'::regclass").fetchone()[0] is True


def test_review_row_keeps_stars_text_and_the_yes_no(db):
    with psycopg.connect(db, autocommit=True) as conn:
        cols = {r[0] for r in conn.execute("SELECT column_name FROM information_schema.columns "
                                           "WHERE table_schema = 'app' AND table_name = 'signoffs'")}
    assert {"rating", "review", "fixed", "no_review"} <= cols and "challenge_id" not in cols


# ---------------- pgvector adapter ----------------
def test_pgvector_adapter_hybrid_search_and_idempotent_upsert(db):
    with psycopg.connect(db, autocommit=True) as conn:
        conn.execute("INSERT INTO kb.documents (doc_id, doc_type, status) VALUES ('man', 'manual', 'active')")
    engine = make_engine(db)
    store, emb = PgVectorStore(engine), FakeEmbedder()
    texts = {"man:1:0": "pump failure repair", "man:2:0": "condenser coil cleaning"}
    docs = [VectorDoc(cid, emb.embed([t])[0], {"text": t, "doc_id": "man", "section_ref": cid.split(":")[1],
                                               "content_hash": "h", "acl_role": "engineer", "product_id": "m1"})
            for cid, t in texts.items()]
    store.upsert(docs)
    store.upsert(docs)  # a re-run changes nothing
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM kb.chunks")).scalar_one() == 2
    assert store.search(emb.embed(["pump failure repair"])[0], top_k=1)[0].id == "man:1:0"
    assert store.search_keyword("condenser coil")[0].id == "man:2:0"
    assert store.search_keyword("pump", filters={"acl_role": "lead"}) == []
    with pytest.raises(ValueError):
        store.search_keyword("pump", filters={"chunk_text; DROP TABLE kb.chunks": "x"})
    with pytest.raises(ValueError):
        store.search([0.0] * 8)  # wrong size
    store.delete(["man:1:0"])
    assert store.search_keyword("pump") == []
    engine.dispose()


# ---------------- in-app notifier ----------------
def test_inapp_notifier_writes_a_row_the_app_can_show(db):
    with psycopg.connect(db, autocommit=True) as conn:
        conn.execute("INSERT INTO app.roles (role) VALUES ('customer')")
        conn.execute("INSERT INTO app.users (user_id, role, name) VALUES ('u1', 'customer', 'A')")
    engine = make_engine(db)
    InAppNotifier(engine).send(NotificationMessage("u1", "review.requested", "Your job is done."))
    with engine.connect() as conn:
        row = conn.execute(text("SELECT kind, text, read_at FROM app.notifications WHERE user_id = 'u1'")).one()
    assert (row.kind, row.text, row.read_at) == ("review.requested", "Your job is done.", None)
    engine.dispose()


# ---------------- knowledge base policies (task 722: kb first) and FORCE ----------------
@pytest.fixture
def kb_seeded(db):
    with psycopg.connect(db, autocommit=True) as conn:
        conn.execute("INSERT INTO kb.documents (doc_id, doc_type, status, acl_role) VALUES "
                     "('pub', 'manual', 'active', 'public'), ('eng', 'sop', 'active', 'engineer'), "
                     "('lead-only', 'bulletin', 'active', 'lead'), ('old', 'manual', 'pending', 'public')")
        for doc in ("pub", "eng", "lead-only", "old"):
            conn.execute("INSERT INTO kb.chunks (chunk_id, doc_id, acl_role, chunk_text) VALUES (%s, %s, "
                         "(SELECT acl_role FROM kb.documents WHERE doc_id = %s), 'text')", (f"{doc}:1:0", doc, doc))
    engine = make_engine(database_url_for_role(db, "app"))
    yield engine
    engine.dispose()


def test_knowledge_acl_by_role_and_only_active_documents(kb_seeded):
    sql_docs, sql_chunks = "SELECT doc_id FROM kb.documents", "SELECT chunk_id FROM kb.chunks"
    assert ids(kb_seeded, RlsContext(role="customer", customer_id="c1"), sql_docs) == ["pub"]
    assert ids(kb_seeded, RlsContext(role="engineer", engineer_id="e1"), sql_docs) == ["eng", "pub"]
    assert ids(kb_seeded, RlsContext(role="engineer", engineer_id="e1"), sql_chunks) == ["eng:1:0", "pub:1:0"]
    assert ids(kb_seeded, RlsContext(role="lead", user_id="x"), sql_docs) == ["eng", "lead-only", "old", "pub"]
    assert ids(kb_seeded, RlsContext.system(), sql_chunks) == ["eng:1:0", "lead-only:1:0", "old:1:0", "pub:1:0"]
    with kb_seeded.connect() as conn:  # no caller set: nothing
        assert conn.execute(text("SELECT count(*) FROM kb.chunks")).scalar_one() == 0


def test_a_pending_document_does_not_leak_through_its_chunks(kb_seeded):
    assert ids(kb_seeded, RlsContext(role="engineer", engineer_id="e1"), "SELECT chunk_id FROM kb.chunks") != []
    assert "old:1:0" not in ids(kb_seeded, RlsContext(role="engineer", engineer_id="e1"), "SELECT chunk_id FROM kb.chunks")


def test_ingest_login_sees_and_writes_all_knowledge_but_api_logins_write_nothing(db, kb_seeded):
    ingest = make_engine(database_url_for_role(db, "ingest"))
    with ingest.begin() as conn:  # no caller context at all: the ingest policy allows it
        assert conn.execute(text("SELECT count(*) FROM kb.chunks")).scalar_one() == 4
        conn.execute(text("INSERT INTO kb.documents (doc_id, doc_type, status) VALUES ('new', 'manual', 'pending')"))
    ingest.dispose()
    with pytest.raises(DBAPIError), rls_transaction(kb_seeded, RlsContext.system()) as conn:
        conn.execute(text("INSERT INTO kb.documents (doc_id, doc_type, status) VALUES ('x', 'manual', 'active')"))


def test_force_row_level_security_is_on_for_every_protected_table(db):
    with psycopg.connect(db) as conn:
        rows = conn.execute(
            "SELECT n.nspname || '.' || c.relname, c.relrowsecurity, c.relforcerowsecurity FROM pg_class c "
            "JOIN pg_namespace n ON n.oid = c.relnamespace WHERE c.relname IN "
            "('tickets', 'chat_threads', 'chat_messages', 'uploads', 'location_access_log', 'documents', 'chunks') "
            "AND n.nspname IN ('svc', 'app', 'kb')").fetchall()
    assert len(rows) == 7 and all(r[1] and r[2] for r in rows), rows


def test_agent_role_sees_only_what_the_caller_may_see(db, seeded):
    agent = make_engine(database_url_for_role(db, "agent"))
    c1 = RlsContext(role="customer", user_id="u1", customer_id="c1")
    assert ids(agent, c1, "SELECT ticket_id FROM svc.tickets") == ["t1"]  # a customer's agent never sees another customer
    assert ids(agent, RlsContext(role="customer", customer_id="nobody"), "SELECT ticket_id FROM svc.tickets") == []
    with agent.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM svc.tickets")).scalar_one() == 0
    agent.dispose()
