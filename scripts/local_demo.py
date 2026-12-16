"""A local demo database with one job ready to walk through (no Azure, no Docker). For learning and testing only.

    uv run python scripts/local_demo.py            (Python 3.11 or 3.12; pgserver does not support 3.13)

It starts a throwaway PostgreSQL in the folder `.local_demo_db`, builds the tables, adds a few made-up rows
(a customer, an engineer, a lead, a chiller), sets the three admin config values, and creates one job that is
already offered to the engineer. Then it prints what to type next and waits. Ctrl+C stops the database.
The made-up values here are demo values, not decisions: the real cost limit and timers are set by the admin.
"""
import os
import subprocess
import sys
from pathlib import Path

import psycopg
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DEMO_ROWS = [
    "INSERT INTO svc.product_models VALUES ('m1','Chiller X100','chiller')",
    "INSERT INTO svc.customers VALUES ('c-1','Demo Customer')",
    "INSERT INTO svc.sites VALUES ('s1','c-1','Pune',18.52,73.85)",
    "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','SN-DEMO-1')",
    "INSERT INTO svc.depots VALUES ('d1','Pune',18.5,73.8)",
    "INSERT INTO svc.engineers (engineer_id, depot_id, name) VALUES ('e-1','d1','Demo Engineer')",
    "INSERT INTO svc.engineer_skills VALUES ('e-1','m1','2099-12-31')",
    "INSERT INTO svc.customer_contacts (contact_id, customer_id, name) VALUES ('ct-1','c-1','Demo Customer')",
    "INSERT INTO app.roles VALUES ('customer','c'),('lead','l'),('engineer','e'),('admin','a')",
    "INSERT INTO app.users (user_id, role, name, contact_id) VALUES ('u-customer','customer','Demo Customer','ct-1')",
    "INSERT INTO app.users (user_id, role, name) VALUES ('u-lead','lead','Demo Lead')",
]
DEMO_CONFIG = {"approval.cost_threshold": 500, "offer.expiry_minutes": 30,
               "approval.timer_minutes_by_priority": {"critical": 15, "high": 60, "medium": 240, "low": 480}}


def main() -> int:
    try:
        import pgserver
    except ModuleNotFoundError:
        print("pgserver is missing. Use Python 3.11 or 3.12 and run: uv sync --frozen --python 3.12", file=sys.stderr)
        return 1
    folder = ROOT / ".local_demo_db"
    server = pgserver.get_server(folder, cleanup_mode="stop")
    url = server.get_uri()
    from scripts import db_init
    with psycopg.connect(url, autocommit=True) as conn:
        for stmt in db_init.statements({role: "demo-only" for role in db_init.ROLES}):
            conn.execute(stmt)
    done = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT,
                          env={**os.environ, "DATABASE_URL": url}, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        print(done.stderr[-1500:], file=sys.stderr)
        return 1

    from app.core.audit.pg import PgAuditWriter
    from app.core.config_service import PgConfigStore, build_config_service
    from app.db.session import make_engine
    from app.modules.tickets import service as tk

    engine = make_engine(url)
    with engine.begin() as conn:
        if conn.execute(text("SELECT count(*) FROM svc.customers")).scalar_one() == 0:
            for sql in DEMO_ROWS:
                conn.execute(text(sql))
    config = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(engine), PgAuditWriter(engine))
    for key, value in DEMO_CONFIG.items():
        config.set(key, value, "local_demo", "demo values")
    ticket = tk.create_ticket(engine, "c-1", "a1", "Chiller not cooling (demo)", "high")
    tk.triage(engine, ticket["ticket_id"])
    tk.route_by_cost(engine, ticket["ticket_id"], 100.0, 2.0, DEMO_CONFIG["approval.cost_threshold"],
                     DEMO_CONFIG["approval.timer_minutes_by_priority"])
    offer = tk.make_offer(engine, ticket["ticket_id"], DEMO_CONFIG["offer.expiry_minutes"])
    engine.dispose()

    print("\nDEMO DATABASE IS READY. Leave this window open.")
    print(f"ticket: {ticket['ticket_id']}   offer: {offer['offer_id']}   engineer: e-1   customer: c-1")
    print("\nIn a SECOND PowerShell window, in this folder, type:")
    print(f'  $env:DATABASE_URL="{url}"')
    print("  uv run uvicorn app.main:app --port 8000")
    print("\nThen follow docs/TEST_BATCH_A.md part 3. Stop everything with Ctrl+C.")
    try:
        while True:
            input()
    except (KeyboardInterrupt, EOFError):
        pass
    server.cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
