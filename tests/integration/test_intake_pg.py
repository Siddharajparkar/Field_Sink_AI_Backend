"""Tasks 302, 303, 304, 311, 314 on a migrated scratch Postgres, as the `app` login, so row-level security is real.

`PgSms` stands in for the real sms-mcp server (M2): it writes the ticket as the person the call acts for.
"""
import asyncio

import psycopg
import pytest
from mcp.server.mcpserver import MCPServer
from sqlalchemy import text

from app.db.rls import RlsContext, rls_transaction
from app.db.session import make_engine
from app.modules.agents.checkpointer import postgres_checkpointer
from app.modules.agents.graphs.intake.tools import TicketTools
from app.modules.agents.tracing import PostgresAgentTracer
from app.modules.customer.chat_repository import PgChatRepository
from app.modules.customer.chat_service import ChatService
from app.modules.customer.repository import PgReader
from app.modules.customer.service import CustomerService, may_review
from app.modules.mcp.acting_as import current
from app.providers.guard.fake import FakeGuard
from app.providers.llm.fake import FakeLLM
from tests.integration.test_database import init_roles
from tests.support import database_url_for_role, make_config, run_alembic

ROWS = [
    "INSERT INTO svc.product_models (model_id, name) VALUES ('m-1', 'Chiller X')",
    "INSERT INTO svc.fault_codes (fault_id, model_id, code, title, severity) VALUES ('f-1', 'm-1', 'E01', 'Low pressure', 'Minor')",
    "INSERT INTO svc.customers (customer_id, name) VALUES ('c-1', 'One'), ('c-2', 'Two')",
    "INSERT INTO svc.sites (site_id, customer_id) VALUES ('s-1', 'c-1'), ('s-2', 'c-2')",
    ("INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no, install_date) VALUES "
     "('a-1', 's-1', 'm-1', 'SN-0001', '2025-01-15'), ('a-2', 's-2', 'm-1', 'SN-0002', NULL)"),
    "INSERT INTO svc.contracts (contract_id, customer_id, asset_id, response_hours) VALUES ('k-1', 'c-1', 'a-1', 4)",
    ("INSERT INTO svc.customer_contacts (contact_id, customer_id, name) VALUES ('ct-1', 'c-1', 'A'), "
     "('ct-2', 'c-2', 'B')"),
    ("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status) VALUES ('T-OLD', 'c-1', 'a-1', 'closed'), "
     "('T-TWO', 'c-2', 'a-2', 'new')"),
    "INSERT INTO app.roles (role) VALUES ('customer')",
    "INSERT INTO app.users (user_id, role, name) VALUES ('u-1', 'customer', 'A'), ('u-2', 'customer', 'B')",
]
ONE = RlsContext(role="customer", user_id="u-1", customer_id="c-1")
TWO = RlsContext(role="customer", user_id="u-2", customer_id="c-2")


class PgSms:
    def __init__(self, engine):
        self.server = MCPServer("sms-test")

        @self.server.tool()
        def create_ticket(customer_id: str, asset_id: str, summary: str, priority: str | None = None,
                          fault_id: str | None = None, idempotency_key: str | None = None) -> dict:
            ticket_id = f"T-{idempotency_key[-6:]}"
            with rls_transaction(engine, current()) as conn:
                conn.execute(text(
                    "INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, fault_id, status, priority, summary, "
                    "created_by_user_id) VALUES (:t, :c, :a, :f, 'new', :p, :s, :u)"),
                    {"t": ticket_id, "c": customer_id, "a": asset_id, "f": fault_id, "p": priority, "s": summary,
                     "u": current().user_id})
            return {"ticket_id": ticket_id, "status": "new"}

    async def call_tool(self, name, args):
        return await self.server.call_tool(name, args)


@pytest.fixture
def db(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for sql in ROWS:
            conn.execute(sql)
    with postgres_checkpointer(scratch_db, setup=True):  # what scripts/setup_checkpointer.py does, admin login
        pass
    return scratch_db


@pytest.fixture
def engine(db):
    eng = make_engine(database_url_for_role(db, "app"))
    yield eng
    eng.dispose()


def new_chat(db, engine, ctx=ONE):
    """A new service object each time, as after a restart: nothing is remembered in memory."""
    url = database_url_for_role(db, "app")
    return ChatService(PgChatRepository(engine), CustomerService(PgReader(engine)), FakeLLM(), FakeGuard(),
                       make_config()[0], lambda: postgres_checkpointer(url), tracer=PostgresAgentTracer(engine),
                       tools=TicketTools(ctx, server=PgSms(engine)))


def test_customer_reads_on_postgres(engine):
    service = CustomerService(PgReader(engine))
    assert service.assets(ONE) == [{"asset_id": "a-1", "site_id": "s-1", "model_id": "m-1", "serial_no": "SN-0001",
                                    "install_date": "2025-01-15", "model_name": "Chiller X"}]
    assert service.asset(ONE, "a-2") is None and service.ticket(ONE, "T-TWO") is None
    assert [c["contact_id"] for c in service.contacts(TWO)] == ["ct-2"]
    assert [t["ticket_id"] for t in service.tickets(ONE)] == ["T-OLD"] and service.open_tickets(ONE) == []
    assert service.response_hours("a-1") == 4 and service.response_hours("a-2") is None


def test_the_whole_conversation_survives_a_restart_at_every_message(db, engine):
    thread_id = new_chat(db, engine).create_thread(ONE)["thread_id"]
    new_chat(db, engine).post(ONE, thread_id, "it is leaking water")
    resumed = new_chat(db, engine).resume(ONE)
    assert resumed["waiting_for_answer"] is True and resumed["thread"]["thread_id"] == thread_id
    assert "error code" in resumed["thread"]["messages"][-1]["text"] and resumed["open_ticket_count"] == 0
    for answer in ("E01", "no", "yes"):
        new_chat(db, engine).post(ONE, thread_id, answer)

    out = new_chat(db, engine).resume(ONE)
    (ticket,) = out["open_tickets"]
    assert out["thread"]["ticket_id"] == ticket["ticket_id"] and out["waiting_for_answer"] is False
    # Minor is P3; the 4 hour contract raises it to P2
    assert (ticket["asset_id"], ticket["fault_id"], ticket["priority"]) == ("a-1", "f-1", "high")
    with psycopg.connect(db) as conn:
        assert conn.execute("SELECT created_by_user_id FROM svc.tickets WHERE ticket_id = %s",
                            (ticket["ticket_id"],)).fetchone() == ("u-1",)
        runs = conn.execute("SELECT status, prompt_version FROM app.agent_runs ORDER BY started_at").fetchall()
    assert runs == [("waiting", "intake.v1")] * 3 + [("completed", "intake.v1")]


def test_another_customer_cannot_see_or_continue_the_thread(db, engine):
    chat = new_chat(db, engine)
    thread_id = chat.create_thread(ONE)["thread_id"]
    assert chat.thread(TWO, thread_id) is None and chat.post(TWO, thread_id, "hi") is None
    assert "thread" not in chat.resume(TWO)
    with rls_transaction(engine, TWO) as conn:
        assert conn.execute(text("SELECT count(*) FROM app.chat_messages")).scalar_one() == 0


def test_row_level_security_stops_a_ticket_for_another_account(engine):
    wrong = RlsContext(role="customer", user_id="u-1", customer_id="c-2")
    ok = asyncio.run(_create(engine, wrong, "c-2"))
    assert ok.is_error is False  # the caller's own account
    with pytest.raises(Exception, match="create_ticket"):
        asyncio.run(_create(engine, ONE, "c-2"))


async def _create(engine, ctx, customer_id):
    from app.modules.mcp.acting_as import acting_as

    with acting_as(ctx):
        return await PgSms(engine).call_tool("create_ticket", {
            "customer_id": customer_id, "asset_id": "a-2", "summary": "x", "idempotency_key": f"k-{ctx.customer_id}-000001"})


def test_the_job_knows_who_raised_its_ticket(db, engine):
    with psycopg.connect(db, autocommit=True) as conn:
        conn.execute("UPDATE svc.tickets SET created_by_user_id = 'u-1' WHERE ticket_id = 'T-OLD'")
        conn.execute("INSERT INTO svc.work_orders (wo_id, ticket_id, status, est_cost) VALUES "
                     "('W-1', 'T-OLD', 'in_progress', 250), ('W-2', 'T-TWO', 'in_progress', NULL)")
    service = CustomerService(PgReader(engine))
    job = service.job("W-1")
    assert job == {"customer_id": "c-1", "created_by_user_id": "u-1", "ticket_id": "T-OLD",
                   "work_order": {"wo_id": "W-1", "ticket_id": "T-OLD", "status": "in_progress", "est_cost": 250.0}}
    assert may_review(job, "u-1", "c-1") and not may_review(job, "u-9", "c-1")
    assert service.job("W-2")["created_by_user_id"] is None and service.job("W-9") is None


def test_migration_0007_goes_down_and_up(db):
    def has_column():
        with psycopg.connect(db) as conn:
            return conn.execute("SELECT count(*) FROM information_schema.columns WHERE table_schema = 'svc' AND "
                                "table_name = 'tickets' AND column_name = 'created_by_user_id'").fetchone()[0] == 1

    assert has_column()
    assert run_alembic(db, "downgrade", "0006").returncode == 0 and not has_column()
    assert run_alembic(db, "upgrade", "head").returncode == 0 and has_column()
