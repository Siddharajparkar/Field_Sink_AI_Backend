"""AI reassignment (B1): why an offer ended, why the engineer was chosen, and whether a reminder went out.

category and reason: what the engineer said when declining or handing a job back. chosen_why: the explanation the
assignment model (or the lead) gave for this engineer. ended_at: when the offer stopped being open.

Revision ID: 0014
Revises: 0013
"""
import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

_COLUMNS = (("category", sa.Text), ("reason", sa.Text), ("chosen_why", sa.Text),
            ("ended_at", sa.DateTime(timezone=True)), ("reminded_at", sa.DateTime(timezone=True)))


def upgrade() -> None:
    for name, kind in _COLUMNS:
        op.add_column("offers", sa.Column(name, kind, nullable=True), schema="app")


def downgrade() -> None:
    for name, _ in _COLUMNS:
        op.drop_column("offers", name, schema="app")
