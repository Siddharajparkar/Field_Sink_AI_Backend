"""Store knowledge chunks and their search indexes in PostgreSQL."""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public")
    op.execute(
        "ALTER TABLE kb.chunks "
        "ADD COLUMN chunk_text TEXT, "
        "ADD COLUMN embedding public.vector(1536), "
        "ADD COLUMN tsv tsvector GENERATED ALWAYS AS "
        "(to_tsvector('simple'::regconfig, coalesce(chunk_text, ''))) STORED"
    )
    op.execute(
        "CREATE INDEX ix_kb_chunks_embedding_hnsw "
        "ON kb.chunks USING hnsw (embedding public.vector_cosine_ops)"
    )
    op.create_index("ix_kb_chunks_tsv_gin", "chunks", ["tsv"], schema="kb", postgresql_using="gin")


def downgrade():
    op.drop_index("ix_kb_chunks_tsv_gin", table_name="chunks", schema="kb")
    op.drop_index("ix_kb_chunks_embedding_hnsw", table_name="chunks", schema="kb")
    op.drop_column("chunks", "tsv", schema="kb")
    op.drop_column("chunks", "embedding", schema="kb")
    op.drop_column("chunks", "chunk_text", schema="kb")
