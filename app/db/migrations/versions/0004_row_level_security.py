"""Row-level security (decision D-019: RBAC plus RLS, plan tasks 721 and 722). Design note: docs/RLS.md.

First the knowledge base (kb.documents, kb.chunks), then the customer-owned tables
(svc.tickets, app.chat_threads, app.chat_messages, app.uploads, app.location_access_log).
FORCE is on, so even the table owner (migrator) is held to the policies. Superusers still bypass.

The backend sets the caller before it queries (app/db/rls.py): app.role, app.user_id, app.customer_id,
app.engineer_id, as transaction-local settings. With nothing set the policies show no rows (fail closed).

Who sees what:
  customer             their own account's rows; knowledge marked public or customer
  engineer             tickets and photos of the work orders assigned to them; knowledge marked public or engineer
  lead, admin, system  everything (system = the backend's own jobs and agents acting for the system)
  ingest (DB login)    reads and writes kb.* only
The app, agent and worker DB logins have no write rights on kb.* at all (grants), and the policies are a second guard.

Revision ID: 0004
Revises: 0003
"""
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

STAFF = "app.ctx('role') IN ('lead', 'admin', 'system')"
KNOWLEDGE_ACL = "(app.ctx('role') IS NOT NULL AND (acl_role IS NULL OR acl_role = 'public' OR acl_role = app.ctx('role')))"  # no caller, no rows

CHUNK_RULE = (f"{STAFF} OR ({KNOWLEDGE_ACL} AND EXISTS "
              "(SELECT 1 FROM kb.documents d WHERE d.doc_id = chunks.doc_id))")
TICKET_RULE = (f"{STAFF} OR (app.ctx('role') = 'customer' AND customer_id = app.ctx('customer_id')) "
               "OR (app.ctx('role') = 'engineer' AND EXISTS (SELECT 1 FROM svc.work_orders w "
               "WHERE w.ticket_id = tickets.ticket_id AND w.engineer_id = app.ctx('engineer_id')))")
UPLOAD_RULE = (f"{STAFF} OR (app.ctx('role') = 'customer' AND created_by = app.ctx('user_id')) "
               "OR (app.ctx('role') = 'engineer' AND ticket_id IN (SELECT ticket_id FROM svc.tickets))")

# table -> {policy name: (command, to, using)}
POLICIES = {
    "kb.documents": {
        "kb_documents_ingest": ("ALL", "ingest", "true"),
        "kb_documents_read": ("SELECT", None, f"{STAFF} OR (status = 'active' AND {KNOWLEDGE_ACL})"),
    },
    "kb.chunks": {
        "kb_chunks_ingest": ("ALL", "ingest", "true"),
        # a chunk is visible when its document is (the document's own policy applies inside this check)
        "kb_chunks_read": ("SELECT", None, CHUNK_RULE),
    },
    "svc.tickets": {
        "tickets_access": ("ALL", None, TICKET_RULE),
    },
    "app.chat_threads": {
        "chat_threads_access": ("ALL", None, f"{STAFF} OR (app.ctx('role') = 'customer' AND user_id = app.ctx('user_id'))"),
    },
    # a message is visible when its thread is (the thread's own policy applies inside this check)
    "app.chat_messages": {
        "chat_messages_access": ("ALL", None, "EXISTS (SELECT 1 FROM app.chat_threads t WHERE t.thread_id = chat_messages.thread_id)"),
    },
    # an engineer sees photos of the tickets they can see (the tickets policy applies inside this check)
    "app.uploads": {
        "uploads_access": ("ALL", None, UPLOAD_RULE),
    },
    "app.location_access_log": {
        "location_access_log_access": ("ALL", None, STAFF),
    },
}

AGENT_TRACE = "app.agent_runs, app.agent_steps"


def upgrade():
    op.execute(
        "CREATE FUNCTION app.ctx(key TEXT) RETURNS TEXT LANGUAGE sql STABLE AS "
        "$$ SELECT nullif(current_setting('app.' || key, true), '') $$")
    for table, policies in POLICIES.items():
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        for name, (command, role, using) in policies.items():
            to = f" TO {role}" if role else ""
            check = f" WITH CHECK ({using})" if command == "ALL" and role else ""
            op.execute(f"CREATE POLICY {name} ON {table} FOR {command}{to} USING ({using}){check}")
    # the agent logs its own runs and steps (granted here because the tables do not exist when db_init runs)
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agent') THEN "
               f"GRANT SELECT, INSERT, UPDATE ON {AGENT_TRACE} TO agent; END IF; END $$")


def downgrade():
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agent') THEN "
               f"REVOKE ALL ON {AGENT_TRACE} FROM agent; END IF; END $$")
    for table, policies in POLICIES.items():
        for name in policies:
            op.execute(f"DROP POLICY {name} ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    op.execute("DROP FUNCTION app.ctx(TEXT)")
