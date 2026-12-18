"""Each Copilot answer remembers which tier answered it (K9).

tier1: a proven case for this model and fault code. tier2: a proven case found by meaning. tier3: the manuals and
procedures. facts_only: the job records only (no passage, or the model was too slow). no_answer: nothing to say,
or the answer was blocked. Questions from the engineer have no tier.

Revision ID: 0013
Revises: 0012
"""
import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("copilot_messages", sa.Column("tier", sa.Text, nullable=True), schema="app")


def downgrade() -> None:
    op.drop_column("copilot_messages", "tier", schema="app")
