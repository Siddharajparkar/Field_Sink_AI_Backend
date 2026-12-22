"""Passkeys (B8): the second step after the password.

passkeys: one row per registered authenticator. passkey_steps: a step token's id, written when it is used, so a
captured sign-in can never be replayed.

Revision ID: 0017
Revises: 0016
"""
import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None
TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table("passkeys",
                    sa.Column("credential_id", sa.Text(), primary_key=True),
                    sa.Column("user_id", sa.Text(), sa.ForeignKey("app.users.user_id"), nullable=False),
                    sa.Column("public_key", sa.LargeBinary(), nullable=False),
                    sa.Column("sign_count", sa.Integer(), nullable=False, server_default="0"),
                    sa.Column("name", sa.Text()),
                    sa.Column("created_at", TS, nullable=False, server_default=sa.text("now()")),
                    sa.Column("last_used_at", TS), schema="app")
    op.create_index("ix_app_passkeys_user", "passkeys", ["user_id"], schema="app")
    op.create_table("passkey_steps",
                    sa.Column("step_id", sa.Text(), primary_key=True),
                    sa.Column("used_at", TS, nullable=False, server_default=sa.text("now()")), schema="app")


def downgrade() -> None:
    op.drop_table("passkey_steps", schema="app")
    op.drop_index("ix_app_passkeys_user", table_name="passkeys", schema="app")
    op.drop_table("passkeys", schema="app")
