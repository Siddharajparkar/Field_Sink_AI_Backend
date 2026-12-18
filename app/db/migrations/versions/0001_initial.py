"""Initial schema: every table in Master Plan Part 3.2 (empty tables).

Type choices (all ids are TEXT because the API contract says ids are strings):
  money NUMERIC(12,2), times TIMESTAMPTZ (UTC), JSON JSONB, flags BOOLEAN.
Rules: foreign keys only INSIDE a schema. Cross-schema links are plain id columns.
No vector columns anywhere (vectors live in Azure AI Search only).

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

T = sa.Text()
TS = sa.TIMESTAMP(timezone=True)
MONEY = sa.Numeric(12, 2)
NUM = sa.Numeric()
NOW = sa.text("now()")

def c(name, type_=T, *args, **kw):
    return sa.Column(name, type_, *args, **kw)


def pk(name):
    return c(name, T, primary_key=True)


def fk(name, target, nullable=False, primary_key=False):
    """Foreign key column. target is 'schema.table.column' (same schema only)."""
    return c(name, T, sa.ForeignKey(target), nullable=nullable and not primary_key, primary_key=primary_key)


def created():
    return c("created_at", TS, nullable=False, server_default=NOW)


def table(schema, name, *items):
    op.create_table(name, *items, schema=schema)


def upgrade():
    for schema in ("svc", "app", "kb"):
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")

    # ---------------- svc: the mock service system ----------------
    table("svc", "product_models", pk("model_id"), c("name", nullable=False), c("family"))
    table("svc", "fault_codes", pk("fault_id"), fk("model_id", "svc.product_models.model_id"),
          c("code", nullable=False), c("title"), c("severity"))
    table("svc", "root_causes", pk("root_cause_id"), fk("fault_id", "svc.fault_codes.fault_id"),
          c("description"), c("typical_fix"), c("typical_hours", NUM))
    table("svc", "parts", pk("part_id"), c("part_no", nullable=False, unique=True), c("name"),
          c("unit_cost", MONEY))
    table("svc", "fault_parts", fk("fault_id", "svc.fault_codes.fault_id", primary_key=True),
          fk("part_id", "svc.parts.part_id", primary_key=True))
    table("svc", "depots", pk("depot_id"), c("city"), c("lat", sa.Float), c("lon", sa.Float))
    table("svc", "stock", fk("depot_id", "svc.depots.depot_id", primary_key=True),
          fk("part_id", "svc.parts.part_id", primary_key=True),
          c("qty", sa.Integer, nullable=False, server_default="0"))
    table("svc", "customers", pk("customer_id"), c("name", nullable=False))
    table("svc", "sites", pk("site_id"), fk("customer_id", "svc.customers.customer_id"),
          c("address"), c("lat", sa.Float), c("lon", sa.Float))
    table("svc", "customer_contacts", pk("contact_id"),
          fk("customer_id", "svc.customers.customer_id"), c("name"), c("email"), c("phone"),
          c("is_signoff", sa.Boolean, nullable=False, server_default=sa.false()))
    table("svc", "assets", pk("asset_id"), fk("site_id", "svc.sites.site_id"),
          fk("model_id", "svc.product_models.model_id"),
          c("serial_no", nullable=False, unique=True), c("qr_code", unique=True),
          c("install_date", sa.Date))
    table("svc", "contracts", pk("contract_id"), fk("customer_id", "svc.customers.customer_id"),
          fk("asset_id", "svc.assets.asset_id"), c("response_hours", NUM))
    table("svc", "engineers", pk("engineer_id"), fk("depot_id", "svc.depots.depot_id"),
          c("name", nullable=False), c("email"), c("phone"))
    table("svc", "engineer_skills",
          fk("engineer_id", "svc.engineers.engineer_id", primary_key=True),
          fk("model_id", "svc.product_models.model_id", primary_key=True),
          c("cert_expires_on", sa.Date))
    table("svc", "engineer_availability", pk("availability_id"),
          fk("engineer_id", "svc.engineers.engineer_id"),
          c("starts_at", TS, nullable=False), c("ends_at", TS, nullable=False))
    table("svc", "tickets", pk("ticket_id"), fk("customer_id", "svc.customers.customer_id"),
          fk("asset_id", "svc.assets.asset_id"), fk("fault_id", "svc.fault_codes.fault_id", nullable=True),
          c("status", nullable=False), c("priority"), c("summary"), created())
    table("svc", "work_orders", pk("wo_id"), fk("ticket_id", "svc.tickets.ticket_id"),
          fk("engineer_id", "svc.engineers.engineer_id", nullable=True),
          c("status", nullable=False), c("est_cost", MONEY), c("est_hours", NUM),
          c("scheduled_at", TS), created())
    table("svc", "work_order_parts", fk("wo_id", "svc.work_orders.wo_id", primary_key=True),
          fk("part_id", "svc.parts.part_id", primary_key=True),
          c("qty", sa.Integer, nullable=False, server_default="1"))
    table("svc", "ticket_events", pk("event_id"), fk("ticket_id", "svc.tickets.ticket_id"),
          c("type", nullable=False), c("payload", JSONB), c("at", TS, nullable=False, server_default=NOW))
    table("svc", "work_orders_history", pk("history_id"), c("asset_id"), c("fault_id"),
          c("root_cause_id"), c("fix"), c("hours", NUM), c("closed_at", TS))

    # ---------------- app: the application ----------------
    # Roles and permissions are data (Part 4.7), so they get tables.
    table("app", "roles", pk("role"), c("description"))
    table("app", "role_permissions", fk("role", "app.roles.role", primary_key=True),
          c("permission", primary_key=True))
    table("app", "users", pk("user_id"), fk("role", "app.roles.role"), c("name", nullable=False),
          c("email", unique=True), c("phone", unique=True), c("password_hash"),
          c("active", sa.Boolean, nullable=False, server_default=sa.true()),
          c("contact_id"), c("engineer_id"), created())  # contact_id, engineer_id: svc ids, no FK
    table("app", "refresh_tokens", pk("token_id"), fk("user_id", "app.users.user_id"),
          c("token_hash", nullable=False), c("expires_at", TS, nullable=False), c("revoked_at", TS))
    table("app", "otp_challenges", pk("challenge_id"), fk("user_id", "app.users.user_id", nullable=True),
          c("identifier", nullable=False), c("purpose", nullable=False),
          c("code_hash", nullable=False), c("expires_at", TS, nullable=False),
          c("attempts", sa.Integer, nullable=False, server_default="0"),
          c("consumed_at", TS), c("wo_id"), created())
    table("app", "chat_threads", pk("thread_id"), fk("user_id", "app.users.user_id"),
          c("ticket_id"), c("language"), created())
    table("app", "chat_messages", pk("message_id"), fk("thread_id", "app.chat_threads.thread_id"),
          c("role", nullable=False), c("text", nullable=False), c("text_en"), created())
    table("app", "agent_runs", pk("run_id"), c("ticket_id"), c("graph", nullable=False),
          c("status", nullable=False), c("prompt_version"), c("cost", MONEY),
          c("started_at", TS, nullable=False, server_default=NOW), c("finished_at", TS))
    table("app", "agent_steps", pk("step_id"), fk("run_id", "app.agent_runs.run_id"),
          c("node", nullable=False), c("tokens", sa.Integer), c("detail", JSONB), created())
    table("app", "approvals", pk("approval_id"), c("ticket_id", nullable=False),
          c("kind", nullable=False), c("status", nullable=False), c("est_cost", MONEY),
          c("due_at", TS), c("decided_by"), c("decided_at", TS), c("note"), created())
    table("app", "offers", pk("offer_id"), c("wo_id", nullable=False), c("engineer_id", nullable=False),
          c("status", nullable=False), c("expires_at", TS), created())
    table("app", "action_proposals", pk("proposal_id"), c("tool", nullable=False), c("args", JSONB),
          c("status", nullable=False), c("created_by"), created())
    table("app", "visits", pk("visit_id"), c("wo_id", nullable=False), c("scheduled_at", TS),
          c("started_at", TS), c("finished_at", TS))
    table("app", "visit_logs", pk("log_id"), fk("visit_id", "app.visits.visit_id"),
          c("raw_notes"), c("structured", JSONB), created())
    table("app", "signoffs", pk("signoff_id"), fk("visit_id", "app.visits.visit_id"), sa.UniqueConstraint("visit_id"),
          fk("challenge_id", "app.otp_challenges.challenge_id", nullable=True),
          c("rating", sa.Integer), c("signed_at", TS))
    table("app", "notifications", pk("notification_id"), fk("user_id", "app.users.user_id"),
          c("kind", nullable=False), c("text", nullable=False), c("read_at", TS), created())
    table("app", "uploads", pk("upload_id"), c("ticket_id"), c("kind", nullable=False),
          c("blob_path"), c("sha256"), c("phash"), c("caption"), c("extracted_code"), c("trust"),
          c("location", JSONB), c("status", nullable=False, server_default="pending"),
          c("consent", sa.Boolean), fk("created_by", "app.users.user_id", nullable=True), created())
    table("app", "location_access_log", pk("log_id"), fk("upload_id", "app.uploads.upload_id"),
          c("viewer_id", nullable=False), c("viewed_at", TS, nullable=False, server_default=NOW))
    table("app", "jobs", pk("job_id"), c("type", nullable=False), c("payload", JSONB),
          c("status", nullable=False, server_default="queued"),
          c("run_after", TS, nullable=False, server_default=NOW),
          c("attempts", sa.Integer, nullable=False, server_default="0"), c("last_error"),
          created(), c("updated_at", TS, nullable=False, server_default=NOW))
    table("app", "idempotency_keys", pk("key"), c("request_hash"), c("status_code", sa.Integer),
          c("response", JSONB), created())
    table("app", "audit_log", pk("audit_id"), c("actor", nullable=False), c("action", nullable=False),
          c("entity"), c("before", JSONB), c("after", JSONB), c("inverse_op", JSONB),
          c("at", TS, nullable=False, server_default=NOW))
    table("app", "config_values", c("key", T, primary_key=True),
          c("scope", T, primary_key=True, server_default="global"),
          c("value", JSONB, nullable=False), c("version", sa.Integer, nullable=False, server_default="1"),
          c("updated_by"), c("updated_at", TS, nullable=False, server_default=NOW))
    table("app", "config_history", pk("history_id"), c("key", nullable=False),
          c("scope", nullable=False, server_default="global"), c("value", JSONB),
          c("version", sa.Integer, nullable=False), c("changed_by"), c("reason"),
          c("changed_at", TS, nullable=False, server_default=NOW))
    table("app", "prompts", pk("prompt_id"), c("name", nullable=False),
          c("version", sa.Integer, nullable=False), c("variant", nullable=False, server_default="default"),
          c("body", nullable=False), c("active", sa.Boolean, nullable=False, server_default=sa.false()),
          sa.UniqueConstraint("name", "version", "variant"))
    table("app", "policy_rules", pk("rule_id"), c("name", nullable=False, unique=True),
          c("rule", JSONB, nullable=False), c("active", sa.Boolean, nullable=False, server_default=sa.true()))
    table("app", "safety_tags", pk("tag_id"), c("tag", nullable=False, unique=True), c("description"))
    # Learning loop. Status values are fixed by the plan; a candidate is never returned by search.
    status_ck = "status IN ('candidate','probation','active','demoted','quarantined')"
    table("app", "resolved_cases", pk("case_id"), c("ticket_id"),
          c("fingerprint", nullable=False, unique=True), c("status", nullable=False, server_default="candidate"),
          c("fault_id"), c("fix"), c("hours", NUM), c("counts", sa.Integer, nullable=False, server_default="1"),
          created(), sa.CheckConstraint(status_ck, name="ck_resolved_cases_status"))
    table("app", "case_links", pk("link_id"), fk("case_id", "app.resolved_cases.case_id"),
          c("duplicate_ticket_id"), c("linked_at", TS, nullable=False, server_default=NOW))
    table("app", "lessons", pk("lesson_id"), fk("case_id", "app.resolved_cases.case_id", nullable=True),
          c("status", nullable=False, server_default="candidate"), c("body"), c("gate_results", JSONB),
          created(), sa.CheckConstraint(status_ck, name="ck_lessons_status"))
    table("app", "recommendations", pk("rec_id"), c("ticket_id"), c("kb_ref"), c("tier"), c("fix"),
          fk("resolved_case_id", "app.resolved_cases.case_id", nullable=True), created())
    table("app", "recommendation_outcomes", pk("outcome_id"), fk("rec_id", "app.recommendations.rec_id"),
          c("followed", sa.Boolean), c("worked", sa.Boolean), c("actual_fix"),
          c("at", TS, nullable=False, server_default=NOW))
    table("app", "retrieval_logs", pk("log_id"), c("query"), c("tier"), c("hits", sa.Integer),
          c("latency_ms", sa.Integer), c("at", TS, nullable=False, server_default=NOW))
    table("app", "eval_runs", pk("run_id"), c("metrics", JSONB), c("started_at", TS, nullable=False, server_default=NOW))
    table("app", "consents", pk("consent_id"), fk("user_id", "app.users.user_id"),
          c("notice_version", nullable=False), c("accepted_at", TS, nullable=False, server_default=NOW))

    # ---------------- kb: knowledge metadata (no text, no vectors) ----------------
    table("kb", "documents", pk("doc_id"), c("doc_type", nullable=False), c("title"), c("product_id"),
          c("version"), c("content_hash"), c("blob_path"), c("acl_role"),
          c("status", nullable=False, server_default="active"))
    table("kb", "chunks", pk("chunk_id"), fk("doc_id", "kb.documents.doc_id"), c("section_ref"),
          c("content_hash"), c("acl_role"), c("product_id"), c("index_status"))
    table("kb", "ingestion_runs", pk("run_id"), c("started_at", TS, nullable=False, server_default=NOW),
          c("finished_at", TS), c("status", nullable=False, server_default="running"),
          c("counts", JSONB), c("orphans", sa.Integer))
    table("kb", "ingestion_errors", pk("error_id"), fk("run_id", "kb.ingestion_runs.run_id"),
          c("stage"), c("message"), c("at", TS, nullable=False, server_default=NOW))


def downgrade():
    # Drop every table this chain created. Schemas stay: they carry the role grants from
    # scripts/db_init.py. alembic_version is left for Alembic itself.
    insp = sa.inspect(op.get_bind())
    for schema in ("kb", "app", "svc"):
        for name in insp.get_table_names(schema=schema):
            if name != "alembic_version":
                op.execute(f'DROP TABLE IF EXISTS {schema}."{name}" CASCADE')
