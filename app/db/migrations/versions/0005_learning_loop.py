"""Columns and one table the learning loop and the fast path need (tasks 560 to 565, 624, 625, 630 to 633).

Only schema app changes. The five database logins keep their rights (new tables get the default grants).

Revision ID: 0005
Revises: 0004
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

TS = sa.TIMESTAMP(timezone=True)
ADDED = {
    "resolved_cases": [
        ("wo_id", sa.Text(), None), ("model_id", sa.Text(), None), ("summary", JSONB(), None),
        ("source_versions", JSONB(), None), ("success_count", sa.Integer(), "0"), ("failure_count", sa.Integer(), "0"),
        ("caution", sa.Boolean(), "false"), ("stale", sa.Boolean(), "false"), ("stale_reason", sa.Text(), None),
        ("published_at", TS, None),
    ],
    "case_links": [("wo_id", sa.Text(), None)],
    "lessons": [("ticket_id", sa.Text(), None), ("rec_id", sa.Text(), None)],
    "recommendation_outcomes": [("scored_at", TS, None)],
}


def upgrade():
    for table, columns in ADDED.items():
        for name, kind, default in columns:
            op.add_column(table, sa.Column(name, kind, nullable=default is None,
                                           server_default=sa.text(default) if default else None), schema="app")
    op.create_index("ix_app_resolved_cases_fault", "resolved_cases", ["fault_id", "model_id"], schema="app")
    op.create_table("shadow_runs", sa.Column("run_id", sa.Text(), primary_key=True), sa.Column("ticket_id", sa.Text()),
                    sa.Column("tier", sa.Text(), nullable=False), sa.Column("case_id", sa.Text(), nullable=False),
                    sa.Column("agrees", sa.Boolean(), nullable=False), sa.Column("fast_ms", sa.Integer(), nullable=False),
                    sa.Column("full_ms", sa.Integer(), nullable=False),
                    sa.Column("at", TS, nullable=False, server_default=sa.text("now()")), schema="app")


def downgrade():
    op.drop_table("shadow_runs", schema="app")
    op.drop_index("ix_app_resolved_cases_fault", table_name="resolved_cases", schema="app")
    for table, columns in ADDED.items():
        for name, _, _ in columns:
            op.drop_column(table, name, schema="app")
