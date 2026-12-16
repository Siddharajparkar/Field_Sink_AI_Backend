"""Ticket description (what the customer told Intake) and the engineer's Copilot conversations.

Revision ID: 0008
Revises: 0007
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

# an engineer sees their own conversations; the backend (system) and the lead see all
OWN = "app.ctx('role') IN ('lead', 'admin', 'system') OR user_id = app.ctx('user_id')"


def upgrade():
    now = sa.text("now()")
    op.add_column("tickets", sa.Column("description", sa.Text), schema="svc")
    op.create_table("copilot_sessions", sa.Column("session_id", sa.Text, primary_key=True),
                    sa.Column("user_id", sa.Text, sa.ForeignKey("app.users.user_id"), nullable=False),
                    sa.Column("wo_id", sa.Text),
                    sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=now),
                    schema="app")
    op.create_table("copilot_messages", sa.Column("message_id", sa.Text, primary_key=True),
                    sa.Column("session_id", sa.Text, sa.ForeignKey("app.copilot_sessions.session_id"), nullable=False),
                    sa.Column("role", sa.Text, nullable=False), sa.Column("text", sa.Text, nullable=False),
                    sa.Column("citations", JSONB),
                    sa.Column("safety_verbatim", sa.Boolean, nullable=False, server_default=sa.false()),
                    sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=now),
                    schema="app")
    of_own_session = ("EXISTS (SELECT 1 FROM app.copilot_sessions s "
                      "WHERE s.session_id = copilot_messages.session_id)")
    for table, rule in (("app.copilot_sessions", OWN), ("app.copilot_messages", of_own_session)):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY {table.split('.')[1]}_access ON {table} FOR ALL USING ({rule})")


def downgrade():
    op.drop_table("copilot_messages", schema="app")
    op.drop_table("copilot_sessions", schema="app")
    op.drop_column("tickets", "description", schema="svc")
