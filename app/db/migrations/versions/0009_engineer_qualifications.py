"""Engineer qualifications: role, level and experience, the certificates that exist and who holds them.

The seed files already held these; until now they were skipped for want of columns and tables.

Revision ID: 0009
Revises: 0008
"""
import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

ENGINEER_COLUMNS = (("role", sa.Text), ("level", sa.Integer), ("years_experience", sa.Integer))


def upgrade():
    for name, kind in ENGINEER_COLUMNS:
        op.add_column("engineers", sa.Column(name, kind), schema="svc")
    op.create_table("certifications", sa.Column("cert_code", sa.Text, primary_key=True),
                    sa.Column("name", sa.Text, nullable=False), sa.Column("issuer", sa.Text),
                    sa.Column("product_family", sa.Text), sa.Column("validity_months", sa.Integer), schema="svc")
    op.create_table("engineer_certifications",
                    sa.Column("engineer_id", sa.Text, sa.ForeignKey("svc.engineers.engineer_id"), primary_key=True),
                    sa.Column("cert_code", sa.Text, sa.ForeignKey("svc.certifications.cert_code"), primary_key=True),
                    sa.Column("cert_no", sa.Text), sa.Column("first_certified_on", sa.Date),
                    sa.Column("issued_on", sa.Date), sa.Column("expires_on", sa.Date),
                    sa.Column("status", sa.Text, nullable=False, server_default="valid"), schema="svc")


def downgrade():
    op.drop_table("engineer_certifications", schema="svc")
    op.drop_table("certifications", schema="svc")
    for name, _ in ENGINEER_COLUMNS:
        op.drop_column("engineers", name, schema="svc")
