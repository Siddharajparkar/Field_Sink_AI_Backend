"""Labour rate per product model (the dataset prices repair hours by model).

Revision ID: 0007
Revises: 0006
"""
import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("product_models", sa.Column("labour_rate_inr_per_hour", sa.Numeric(12, 2)), schema="svc")


def downgrade():
    op.drop_column("product_models", "labour_rate_inr_per_hour", schema="svc")
