"""The special certificates a repair needs, per root cause (a list separated by ';', as the dataset gives it).

Revision ID: 0010
Revises: 0009
"""
import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("root_causes", sa.Column("required_certs", sa.Text), schema="svc")


def downgrade():
    op.drop_column("root_causes", "required_certs", schema="svc")
