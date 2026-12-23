"""Job on hold (B4): an engineer pauses an accepted or started job with a reason, and resumes it later.

held_from: the work order status to go back to. hold_category and hold_reason: what the engineer said.

Revision ID: 0015
Revises: 0014
"""
import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

_COLUMNS = (("held_from", sa.Text), ("hold_category", sa.Text), ("hold_reason", sa.Text),
            ("held_at", sa.DateTime(timezone=True)))


def upgrade() -> None:
    for name, kind in _COLUMNS:
        op.add_column("work_orders", sa.Column(name, kind, nullable=True), schema="svc")


def downgrade() -> None:
    for name, _ in _COLUMNS:
        op.drop_column("work_orders", name, schema="svc")
