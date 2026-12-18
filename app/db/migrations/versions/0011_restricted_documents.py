"""Restricted documents: an engineer reads one only while holding the certificates it needs.

`kb.documents.required_certs` (';'-separated, optional) names them. Left empty, they are the certificates the repairs of
the document's product model (or, for a model with none, of its family) list. A document with neither stays closed to engineers.

Revision ID: 0011
Revises: 0010
"""
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

STAFF = "app.ctx('role') IN ('lead', 'admin', 'system')"
ACL = "(app.ctx('role') IS NOT NULL AND (acl_role IS NULL OR acl_role = 'public' OR acl_role = app.ctx('role')))"
# the documents' columns, by table: kb.chunks has no required_certs, so its document supplies them
HELD = "(acl_role = 'restricted' AND app.holds_certificates(product_id, required_certs))"

HOLDS = """
CREATE FUNCTION app.holds_certificates(model TEXT, named TEXT) RETURNS BOOLEAN LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
  WITH needed AS (
    SELECT DISTINCT trim(c) AS cert_code
    FROM unnest(string_to_array(coalesce(nullif(named, ''), (
           SELECT string_agg(r.required_certs, ';') FROM svc.root_causes r JOIN svc.fault_codes f USING (fault_id)
           WHERE f.model_id = model), (
           SELECT string_agg(r.required_certs, ';') FROM svc.root_causes r JOIN svc.fault_codes f USING (fault_id)
           JOIN svc.product_models m ON m.model_id = f.model_id
           WHERE m.family = (SELECT family FROM svc.product_models WHERE model_id = model))), ';')) AS c
    WHERE trim(c) <> ''
  )
  SELECT app.ctx('role') = 'engineer'
     AND EXISTS (SELECT 1 FROM needed)
     AND NOT EXISTS (SELECT 1 FROM needed n WHERE NOT EXISTS (
           SELECT 1 FROM svc.engineer_certifications h
           WHERE h.engineer_id = app.ctx('engineer_id') AND h.cert_code = n.cert_code
             AND h.status = 'valid' AND (h.expires_on IS NULL OR h.expires_on >= CURRENT_DATE)))
$$
"""


def _policies(documents: str, chunks: str) -> None:
    op.execute(f"ALTER POLICY kb_documents_read ON kb.documents USING ({STAFF} OR (status = 'active' AND {documents}))")
    op.execute(f"ALTER POLICY kb_chunks_read ON kb.chunks USING ({STAFF} OR {chunks})")


def upgrade():
    op.execute("ALTER TABLE kb.documents ADD COLUMN required_certs TEXT")
    op.execute(HOLDS)
    _policies(f"({ACL} OR {HELD})",
              f"(EXISTS (SELECT 1 FROM kb.documents d WHERE d.doc_id = chunks.doc_id) AND ({ACL} OR "
              "(acl_role = 'restricted' AND app.ctx('role') = 'engineer')))")


def downgrade():
    _policies(ACL, f"({ACL} AND EXISTS (SELECT 1 FROM kb.documents d WHERE d.doc_id = chunks.doc_id))")
    op.execute("DROP FUNCTION app.holds_certificates(TEXT, TEXT)")
    op.execute("ALTER TABLE kb.documents DROP COLUMN required_certs")
