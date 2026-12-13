"""Create schemas svc, app, kb, the vector extension and the five database roles with the right grants.

Run once by M1 with the admin login (plan step P0.2):
    ADMIN_DATABASE_URL=...  and one password per role: APP_DB_PASSWORD, AGENT_DB_PASSWORD, WORKER_DB_PASSWORD,
    INGEST_DB_PASSWORD, MIGRATOR_DB_PASSWORD         python scripts/db_init.py

Nothing secret is stored or printed. Safe to run twice (idempotent). Roles (plan Part 3.4):
  app       the API: read and write svc and app, read kb
  agent     the graphs, least privilege: read svc and kb, write only the agent trace tables
  worker    the job worker: same as app
  ingest    ingestion: read and write kb only, nothing else
  migrator  owns the schemas and tables and runs Alembic. Nobody uses the admin login for daily work.
Row-level security (migration 0004, FORCE) decides which rows each caller sees. Tables created later by the admin
login or by migrator get the same grants through default privileges.
"""
import os
import sys

import psycopg
from psycopg import sql

SCHEMAS = ("svc", "app", "kb")
ROLES = ("app", "agent", "worker", "ingest", "migrator")
RW = "SELECT, INSERT, UPDATE, DELETE"


def _i(name):
    return sql.Identifier(name)


def password_var(role: str) -> str:
    return f"{role.upper()}_DB_PASSWORD"


def statements(passwords: dict[str, str]) -> list[sql.Composable]:
    out: list[sql.Composable] = []
    for role in ROLES:
        out.append(sql.SQL(
            "DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = {name}) "
            "THEN CREATE ROLE {role} LOGIN; END IF; END $$").format(name=sql.Literal(role), role=_i(role)))
        out.append(sql.SQL("ALTER ROLE {role} LOGIN PASSWORD {pw}").format(role=_i(role), pw=sql.Literal(passwords[role])))
    for schema in SCHEMAS:
        out.append(sql.SQL("CREATE SCHEMA IF NOT EXISTS {s}").format(s=_i(schema)))
        out.append(sql.SQL("REVOKE ALL ON SCHEMA {s} FROM PUBLIC").format(s=_i(schema)))
        out.append(sql.SQL("GRANT ALL ON SCHEMA {s} TO migrator").format(s=_i(schema)))
    out.append(sql.SQL("GRANT migrator TO CURRENT_USER"))  # so the admin login may set migrator's default privileges
    out.append(sql.SQL("CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public"))
    # Alembic runs as migrator, and "CREATE SCHEMA IF NOT EXISTS" needs this right even when the schema is there.
    # The database name is only known on the server, hence the DO block.
    out.append(sql.SQL("DO $$ BEGIN EXECUTE format('GRANT CREATE ON DATABASE %I TO migrator', "
                       "current_database()); END $$"))

    def grant(role, schema, privs):
        s, r = _i(schema), _i(role)
        stmts = [sql.SQL("GRANT USAGE ON SCHEMA {s} TO {r}").format(s=s, r=r),
                 sql.SQL("GRANT " + privs + " ON ALL TABLES IN SCHEMA {s} TO {r}").format(s=s, r=r),
                 sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {s} TO {r}").format(s=s, r=r)]
        for owner in ("CURRENT_USER", "migrator"):  # tables made later by the admin login or by migrator
            stmts.append(sql.SQL("ALTER DEFAULT PRIVILEGES FOR ROLE {o} IN SCHEMA {s} GRANT " + privs +
                                 " ON TABLES TO {r}").format(o=sql.SQL(owner), s=s, r=r))
        return stmts

    for role in ("app", "worker"):
        out += grant(role, "svc", RW) + grant(role, "app", RW) + grant(role, "kb", "SELECT")
    out += grant("ingest", "kb", RW)
    # agent: least privilege. Read the system of record and the knowledge base. Its own trace tables are
    # granted by migration 0004 (they do not exist yet when this program runs).
    out += grant("agent", "svc", "SELECT") + grant("agent", "kb", "SELECT")
    out.append(sql.SQL("GRANT USAGE ON SCHEMA app TO agent"))
    return out


def main() -> int:
    admin_url = os.environ.get("ADMIN_DATABASE_URL")
    passwords = {role: os.environ.get(password_var(role)) for role in ROLES}
    missing = [n for n, v in [("ADMIN_DATABASE_URL", admin_url), *[(password_var(r), p) for r, p in passwords.items()]] if not v]
    if missing:
        print("Missing environment variables: " + ", ".join(missing), file=sys.stderr)
        return 1
    with psycopg.connect(admin_url, autocommit=True) as conn:
        for stmt in statements(passwords):
            conn.execute(stmt)
    print("OK: schemas svc, app, kb, the vector extension and roles app, agent, worker, ingest, migrator are ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
