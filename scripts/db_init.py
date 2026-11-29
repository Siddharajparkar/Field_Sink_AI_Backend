"""Create schemas svc, app, kb and roles app_rw, ingest_rw with the right grants.

Run once by M1 with the admin login:
    ADMIN_DATABASE_URL=...  APP_RW_PASSWORD=...  INGEST_RW_PASSWORD=...  python scripts/db_init.py

Nothing secret is stored or printed. Safe to run twice (idempotent).
No pgvector is installed. Grants:
  app_rw     read and write svc.* and app.*; read-only on kb.*
  ingest_rw  read and write kb.* only; no access to svc or app
"""
import os
import sys

import psycopg
from psycopg import sql

SCHEMAS = ("svc", "app", "kb")
ROLES = {"app_rw": "APP_RW_PASSWORD", "ingest_rw": "INGEST_RW_PASSWORD"}


def _ident(name):
    return sql.Identifier(name)


def statements(passwords: dict[str, str]) -> list[sql.Composable]:
    out: list[sql.Composable] = []
    for role, pw in passwords.items():
        out.append(sql.SQL(
            "DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = {name}) "
            "THEN CREATE ROLE {role} LOGIN; END IF; END $$"
        ).format(name=sql.Literal(role), role=_ident(role)))
        out.append(sql.SQL("ALTER ROLE {role} LOGIN PASSWORD {pw}").format(role=_ident(role), pw=sql.Literal(pw)))
    for schema in SCHEMAS:
        out.append(sql.SQL("CREATE SCHEMA IF NOT EXISTS {s}").format(s=_ident(schema)))
        out.append(sql.SQL("REVOKE ALL ON SCHEMA {s} FROM PUBLIC").format(s=_ident(schema)))

    def grant(role, schema, privs):
        s, r = _ident(schema), _ident(role)
        return [
            sql.SQL("GRANT USAGE ON SCHEMA {s} TO {r}").format(s=s, r=r),
            sql.SQL("GRANT " + privs + " ON ALL TABLES IN SCHEMA {s} TO {r}").format(s=s, r=r),
            sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {s} TO {r}").format(s=s, r=r),
            # Tables created later by the admin login (Alembic) get the same grants.
            sql.SQL("ALTER DEFAULT PRIVILEGES IN SCHEMA {s} GRANT " + privs + " ON TABLES TO {r}").format(s=s, r=r),
            sql.SQL("ALTER DEFAULT PRIVILEGES IN SCHEMA {s} GRANT USAGE, SELECT ON SEQUENCES TO {r}").format(s=s, r=r),
        ]

    rw = "SELECT, INSERT, UPDATE, DELETE"
    out += grant("app_rw", "svc", rw) + grant("app_rw", "app", rw) + grant("app_rw", "kb", "SELECT")
    out += grant("ingest_rw", "kb", rw)
    return out


def main() -> int:
    admin_url = os.environ.get("ADMIN_DATABASE_URL")
    passwords = {role: os.environ.get(var) for role, var in ROLES.items()}
    missing = [n for n, v in [("ADMIN_DATABASE_URL", admin_url), *[(ROLES[r], p) for r, p in passwords.items()]] if not v]
    if missing:
        print("Missing environment variables: " + ", ".join(missing), file=sys.stderr)
        return 1
    with psycopg.connect(admin_url, autocommit=True) as conn:
        for stmt in statements(passwords):
            conn.execute(stmt)
    print("OK: schemas svc, app, kb and roles app_rw, ingest_rw are ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
