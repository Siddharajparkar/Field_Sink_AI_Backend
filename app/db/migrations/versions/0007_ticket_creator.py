"""Who raised the ticket (tasks 304 and 314): the customer user who is asked to review and sign off the finished job.

A plain id, no foreign key: app.users is in another schema, and 0001's rule is "foreign keys only INSIDE a schema".
Nullable: tickets from before this migration, and tickets from the webhook, have no creator.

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
    op.add_column("tickets", sa.Column("created_by_user_id", sa.Text()), schema="svc")


def downgrade():
    op.drop_column("tickets", "created_by_user_id", schema="svc")
