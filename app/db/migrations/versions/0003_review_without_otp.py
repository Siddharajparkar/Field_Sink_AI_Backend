"""Customer review without one-time codes (decision D-023).

The customer submits stars, a written review and "Is the problem fixed?". No review in 48 hours closes the job,
flagged "no review". So the code table goes away and the review row keeps the answer.
(app.signoffs keeps its name from the plan's data model: rating = stars, review = text, fixed = yes or no.)

Revision ID: 0003
Revises: 0002
"""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE app.signoffs DROP COLUMN challenge_id")  # also drops its foreign key
    op.execute("ALTER TABLE app.signoffs ADD COLUMN review TEXT, ADD COLUMN fixed BOOLEAN, "
               "ADD COLUMN no_review BOOLEAN NOT NULL DEFAULT false")
    op.execute("DROP TABLE app.otp_challenges")


def downgrade():
    op.execute(
        "CREATE TABLE app.otp_challenges ("
        "challenge_id TEXT PRIMARY KEY, user_id TEXT REFERENCES app.users (user_id), "
        "identifier TEXT NOT NULL, purpose TEXT NOT NULL, code_hash TEXT NOT NULL, "
        "expires_at TIMESTAMPTZ NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, consumed_at TIMESTAMPTZ, "
        "wo_id TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now())")
    op.execute("ALTER TABLE app.signoffs DROP COLUMN no_review, DROP COLUMN fixed, DROP COLUMN review")
    op.execute("ALTER TABLE app.signoffs ADD COLUMN challenge_id TEXT REFERENCES app.otp_challenges (challenge_id)")
