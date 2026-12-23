"""Notifications carry what they are about (B7): the ticket id, so a tap opens the ticket.

Revision ID: 0016
Revises: 0015
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("notifications", sa.Column("payload", postgresql.JSONB, nullable=True), schema="app")


def downgrade() -> None:
    op.drop_column("notifications", "payload", schema="app")
