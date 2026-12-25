"""First come, first served offers, and the questions a chat message asks.

app.offers.mode: how the offer was made ('ranked' = the model chose one engineer, 'fcfs' = sent to every qualified
engineer, first to accept gets it). The unique index lets a work order have only one accepted offer, so two engineers
accepting at the same moment can never both win. app.chat_messages.ask: what the assistant is asking for ('equipment'),
so the screen shows the equipment cards whenever it is asked, not by reading the words.

Revision ID: 0020
Revises: 0019
"""
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE app.offers ADD COLUMN mode text NOT NULL DEFAULT 'ranked'")
    op.execute("CREATE UNIQUE INDEX ux_offers_one_accepted ON app.offers (wo_id) WHERE status = 'accepted'")
    op.execute("ALTER TABLE app.chat_messages ADD COLUMN ask text")
    # who did each earlier repair, so "Fixed before" can name the engineer (the seeded history had no engineer column)
    op.execute("ALTER TABLE svc.work_orders_history ADD COLUMN engineer_id text")


def downgrade() -> None:
    op.execute("ALTER TABLE svc.work_orders_history DROP COLUMN engineer_id")
    op.execute("ALTER TABLE app.chat_messages DROP COLUMN ask")
    op.execute("DROP INDEX app.ux_offers_one_accepted")
    op.execute("ALTER TABLE app.offers DROP COLUMN mode")
