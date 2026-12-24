"""What was read from each photo, stored once so triage, the Copilot and the screens do not read it again.

app.upload_analysis: one row per picture. adapter says who read it (azure, llm, fake); status is read, nothing_found,
failed or blocked; error_codes and model are only what passed the catalogue check; confirmed is the customer's answer
to "is this what your machine shows?" (null until they answer).

Revision ID: 0019
Revises: 0018
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None
TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table("upload_analysis",
                    sa.Column("upload_id", sa.Text(), primary_key=True),
                    sa.Column("ticket_id", sa.Text(), nullable=False),
                    sa.Column("adapter", sa.Text(), nullable=False),
                    sa.Column("status", sa.Text(), nullable=False),
                    sa.Column("caption", sa.Text()),
                    sa.Column("ocr_text", sa.Text()),
                    sa.Column("error_codes", JSONB(), nullable=False, server_default="[]"),
                    sa.Column("unknown_codes", JSONB(), nullable=False, server_default="[]"),
                    sa.Column("model", sa.Text()),
                    sa.Column("tags", JSONB(), nullable=False, server_default="[]"),
                    sa.Column("quality", sa.Text()),
                    sa.Column("model_matches", sa.Boolean()),
                    sa.Column("picture_hash", sa.Text()),
                    sa.Column("error", sa.Text()),
                    sa.Column("confirmed", sa.Boolean()),
                    sa.Column("created_at", TS, nullable=False, server_default=sa.text("now()")),
                    schema="app")
    op.create_index("ix_upload_analysis_ticket", "upload_analysis", ["ticket_id"], schema="app")
    op.execute("ALTER TABLE app.upload_analysis ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE app.upload_analysis FORCE ROW LEVEL SECURITY")
    # a reading is visible when its photo is (the uploads policy applies inside this check)
    op.execute("CREATE POLICY upload_analysis_access ON app.upload_analysis FOR ALL USING "
               "(EXISTS (SELECT 1 FROM app.uploads u WHERE u.upload_id = upload_analysis.upload_id))")


def downgrade() -> None:
    op.execute("DROP POLICY upload_analysis_access ON app.upload_analysis")
    op.drop_index("ix_upload_analysis_ticket", table_name="upload_analysis", schema="app")
    op.drop_table("upload_analysis", schema="app")
