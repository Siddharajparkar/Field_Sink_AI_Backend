"""Every change to the business records is logged with what was there before, by the database itself.

A trigger writes app.audit_log for inserts, updates and deletes, whichever code did them; the Undo on the audit
screen puts the earlier values back (app/modules/tool_gateway/changes.py).

Revision ID: 0012
Revises: 0011
"""
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

TABLES = {"svc.tickets": "ticket_id", "svc.work_orders": "wo_id", "svc.engineer_availability": "availability_id",
          "svc.customer_contacts": "contact_id", "app.approvals": "approval_id"}

LOG = """
CREATE FUNCTION app.log_change() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER AS $$
DECLARE
  old_row jsonb := CASE WHEN TG_OP <> 'INSERT' THEN to_jsonb(OLD) END;
  new_row jsonb := CASE WHEN TG_OP <> 'DELETE' THEN to_jsonb(NEW) END;
  row_id text := coalesce(new_row, old_row) ->> TG_ARGV[0];
BEGIN
  IF old_row IS DISTINCT FROM new_row THEN
    INSERT INTO app.audit_log (audit_id, actor, action, entity, before, after, inverse_op)
    VALUES (replace(gen_random_uuid()::text, '-', ''),
            coalesce(nullif(current_setting('app.user_id', true), ''),
                     nullif(current_setting('app.role', true), ''), 'system'),
            'change.' || TG_TABLE_NAME || '.' || lower(TG_OP), row_id, old_row, new_row,
            jsonb_build_object('op', 'row', 'table', TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME,
                               'key', TG_ARGV[0], 'id', row_id));
  END IF;
  RETURN NULL;
END $$
"""


def upgrade():
    op.execute(LOG)
    for table, key in TABLES.items():
        op.execute(f"CREATE TRIGGER log_change AFTER INSERT OR UPDATE OR DELETE ON {table} "
                   f"FOR EACH ROW EXECUTE FUNCTION app.log_change('{key}')")


def downgrade():
    for table in TABLES:
        op.execute(f"DROP TRIGGER log_change ON {table}")
    op.execute("DROP FUNCTION app.log_change()")
