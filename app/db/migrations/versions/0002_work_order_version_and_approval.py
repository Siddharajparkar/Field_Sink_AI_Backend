"""Add optimistic concurrency and approval reference to service work orders.

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("work_orders", sa.Column("version", sa.Integer(), nullable=False, server_default="1"), schema="svc")
    op.add_column("work_orders", sa.Column("approval_ref", sa.Text(), nullable=True), schema="svc")


def downgrade():
    op.drop_column("work_orders", "approval_ref", schema="svc")
    op.drop_column("work_orders", "version", schema="svc")
