"""The 120-day learning refresh: when a learned fix was last confirmed, and which newer fix replaced it.

app.resolved_cases and app.lessons: `last_confirmed_at` (a followed success or the lead's approval sets it) and
`superseded_by` (the id of a newer fix for the same fault and model; the older fix is kept and still found, only ranked
after the newer one). Existing rows get a date here, so nothing needs a separate backfill step. Columns only: RLS and
grants stay as they are.

Revision ID: 0021
Revises: 0020
"""
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE app.resolved_cases ADD COLUMN last_confirmed_at timestamptz, ADD COLUMN superseded_by text")
    op.execute("ALTER TABLE app.lessons ADD COLUMN last_confirmed_at timestamptz, ADD COLUMN superseded_by text")
    op.execute("UPDATE app.resolved_cases SET last_confirmed_at = COALESCE(published_at, created_at)")
    op.execute("UPDATE app.lessons SET last_confirmed_at = created_at")


def downgrade() -> None:
    op.execute("ALTER TABLE app.lessons DROP COLUMN superseded_by, DROP COLUMN last_confirmed_at")
    op.execute("ALTER TABLE app.resolved_cases DROP COLUMN superseded_by, DROP COLUMN last_confirmed_at")
