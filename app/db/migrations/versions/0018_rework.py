"""Reopened tickets (rework): a customer who says "not fixed" opens the next round of the same ticket.

svc.work_orders.round: 1 for the first visit, 2 for the first rework and so on. reopened_from_wo_id: the work order the
customer was answering. app.rework_rounds: one row per reopening: what the customer said, the brief the model wrote from
the earlier visit, and the work order of the new round.

Revision ID: 0018
Revises: 0017
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None
TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column("work_orders", sa.Column("round", sa.Integer(), nullable=False, server_default="1"), schema="svc")
    op.add_column("work_orders", sa.Column("reopened_from_wo_id", sa.Text(), nullable=True), schema="svc")
    op.create_table("rework_rounds",
                    sa.Column("rework_id", sa.Text(), primary_key=True),
                    sa.Column("ticket_id", sa.Text(), nullable=False),
                    sa.Column("round", sa.Integer(), nullable=False),
                    sa.Column("from_wo_id", sa.Text(), nullable=False),
                    sa.Column("to_wo_id", sa.Text()),
                    sa.Column("stars", sa.Integer()),
                    sa.Column("customer_text", sa.Text()),
                    sa.Column("brief", JSONB()),
                    sa.Column("status", sa.Text(), nullable=False, server_default="open"),
                    sa.Column("created_at", TS, nullable=False, server_default=sa.text("now()")), schema="app")
    op.create_index("ix_rework_rounds_ticket", "rework_rounds", ["ticket_id"], schema="app")


def downgrade() -> None:
    op.drop_index("ix_rework_rounds_ticket", table_name="rework_rounds", schema="app")
    op.drop_table("rework_rounds", schema="app")
    op.drop_column("work_orders", "reopened_from_wo_id", schema="svc")
    op.drop_column("work_orders", "round", schema="svc")
