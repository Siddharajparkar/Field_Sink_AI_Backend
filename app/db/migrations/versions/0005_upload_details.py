"""Upload details for task FSA-401: what was sent, what was stored, and both SHA-256 hashes.

app.uploads (from 0001) stays the one attachments table. This adds the columns the upload service fills.
ticket_id stays a plain id (no foreign key): svc.tickets is in another schema, and 0001's rule is
"foreign keys only INSIDE a schema". The image bytes live in Blob storage; only blob_path is kept here.

Numbered 0005 because M1's task 720 branch brings 0002_kb_pgvector .. 0004_row_level_security.
If those reach main first, change down_revision below to their last revision ("0004") before merging.

Revision ID: 0005
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0001"
branch_labels = None
depends_on = None

COLUMNS = (
    ("original_filename", sa.Text()),       # as sent by the client, cleaned; display only, never a path
    ("content_type", sa.Text()),            # type of the stored file (always image/jpeg)
    ("original_content_type", sa.Text()),   # type found from the uploaded bytes
    ("size_bytes", sa.BigInteger()),        # stored JPEG
    ("original_size_bytes", sa.BigInteger()),
    ("original_sha256", sa.Text()),         # sha256 (from 0001) is the stored JPEG's hash
    ("width", sa.Integer()),
    ("height", sa.Integer()),
)


def upgrade():
    for name, type_ in COLUMNS:
        op.add_column("uploads", sa.Column(name, type_), schema="app")
    op.create_index("ix_uploads_ticket_id", "uploads", ["ticket_id"], schema="app")
    op.create_index("ix_uploads_original_sha256", "uploads", ["original_sha256"], schema="app")
    op.create_unique_constraint("uq_uploads_blob_path", "uploads", ["blob_path"], schema="app")


def downgrade():
    op.drop_constraint("uq_uploads_blob_path", "uploads", schema="app")
    op.drop_index("ix_uploads_original_sha256", table_name="uploads", schema="app")
    op.drop_index("ix_uploads_ticket_id", table_name="uploads", schema="app")
    for name, _ in reversed(COLUMNS):
        op.drop_column("uploads", name, schema="app")
