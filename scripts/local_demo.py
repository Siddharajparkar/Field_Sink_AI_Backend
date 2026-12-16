"""Run the whole backend on this laptop with demo data (no Azure, no Docker). For learning and testing only.

    uv run python scripts/local_demo.py            (Python 3.11 or 3.12; pgserver does not support 3.13)

It starts a throwaway PostgreSQL in your user folder (`.fieldserve/demo_db`, or FIELDSERVE_DB_DIR), creates the database logins and tables, adds made-up users
and one offered job, then starts the API (port 8000) and the job worker, using the same restricted database
logins a real server would use. Ctrl+C stops everything.

Staff password: set SEED_DEMO_PASSWORD, or a new one is made and printed on each start.
The made-up values here are demo values, not decisions: the real cost limit and timers are set by the admin.
"""
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

import psycopg
from sqlalchemy import text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PORT = int(os.environ.get("PORT", "8000"))
TIMER_SECONDS = 60
DEMO_CUSTOMER = ("customer@example.invalid", "9000000001")
DEMO_ROWS = [
    "INSERT INTO svc.product_models VALUES ('m1','Chiller X100','chiller')",
    "INSERT INTO svc.fault_codes VALUES ('f1','m1','E101','Unit not cooling','high')",
    "INSERT INTO svc.fault_codes VALUES ('f2','m1','E205','Compressor failure and tripping','critical')",
    "INSERT INTO svc.root_causes VALUES ('r1','f1','Fan motor failed','Replace the fan motor',2)",
    "INSERT INTO svc.root_causes VALUES ('r2','f2','Compressor burnt out','Replace the compressor',6)",
    "INSERT INTO svc.parts VALUES ('p1','FAN-1','Fan motor',120)",
    "INSERT INTO svc.parts VALUES ('p2','CMP-1','Compressor',900)",
    "INSERT INTO svc.fault_parts VALUES ('f1','p1')",
    "INSERT INTO svc.fault_parts VALUES ('f2','p2')",
    "INSERT INTO svc.customers VALUES ('c-1','Demo Customer')",
    "INSERT INTO svc.sites VALUES ('s1','c-1','Pune',18.52,73.85)",
    "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','SN-DEMO-1')",
    "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a2','s1','m1','SN-DEMO-2')",
    "INSERT INTO svc.depots VALUES ('d1','Pune',18.5,73.8)",
    "INSERT INTO svc.engineers (engineer_id, depot_id, name, email) VALUES ('e-1','d1','Demo Engineer','engineer@example.invalid')",
    "INSERT INTO svc.engineer_skills VALUES ('e-1','m1','2099-12-31')",
    "INSERT INTO svc.customer_contacts (contact_id, customer_id, name, email, phone) VALUES ('ct-1','c-1','Demo Customer','customer@example.invalid','9000000001')",
    "INSERT INTO app.roles VALUES ('customer','c'),('lead','l'),('engineer','e'),('admin','a')",
    "INSERT INTO app.users (user_id, role, name, email, phone, contact_id) VALUES ('u-customer','customer','Demo Customer','customer@example.invalid','9000000001','ct-1')",
    "INSERT INTO app.users (user_id, role, name, email, engineer_id) VALUES ('u-engineer','engineer','Demo Engineer','engineer@example.invalid','e-1')",
    "INSERT INTO app.users (user_id, role, name, email) VALUES ('u-lead','lead','Demo Lead','lead@example.invalid')",
    "INSERT INTO app.users (user_id, role, name, email) VALUES ('u-admin','admin','Demo Admin','admin@example.invalid')",
]
DEMO_CONFIG = {"approval.cost_threshold": 500, "offer.expiry_minutes": 30, "auth.lockout_minutes": 15,
               "estimate.labour_rate_per_hour": 40,
               "approval.timer_minutes_by_priority": {"critical": 15, "high": 60, "medium": 240, "low": 480}}


def serve(env: dict[str, str], engine) -> None:
    """The API and the worker as two processes, plus the timer sweep. Returns when either one stops."""
    from app.jobs.runner import enqueue

    commands = [[sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
                [sys.executable, "-m", "app.jobs.runner"]]
    processes = [subprocess.Popen(c, cwd=ROOT, env=env) for c in commands]
    try:
        last = 0.0
        while all(p.poll() is None for p in processes):
            if time.monotonic() - last >= TIMER_SECONDS:
                enqueue(engine, "ticket_timers", {})
                last = time.monotonic()
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in processes:  # only the two started here
            p.terminate()
        for p in processes:
            p.wait(timeout=10)


def main() -> int:
    try:
        import pgserver
    except ModuleNotFoundError:
        print("pgserver is missing. Use Python 3.11 or 3.12 and run: uv sync --frozen --python 3.12", file=sys.stderr)
        return 1
    # outside the project: a cloud-sync folder (OneDrive) can damage a running database
    folder = Path(os.environ.get("FIELDSERVE_DB_DIR") or Path.home() / ".fieldserve" / "demo_db")
    folder.parent.mkdir(parents=True, exist_ok=True)
    server = pgserver.get_server(folder, cleanup_mode="stop")
    url = server.get_uri()
    from scripts import db_init
    db_passwords = {role: secrets.token_hex(16) for role in db_init.ROLES}
    with psycopg.connect(url, autocommit=True) as conn:
        for stmt in db_init.statements(db_passwords):
            conn.execute(stmt)
    done = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT,
                          env={**os.environ, "DATABASE_URL": url}, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        print(done.stderr[-1500:], file=sys.stderr)
        return 1

    from app.core.audit.pg import PgAuditWriter
    from app.core.config_service import PgConfigStore, build_config_service
    from app.core.passwords import hash_password
    from app.db.session import make_engine
    from app.modules.tickets import service as tk

    def as_role(role: str) -> str:
        return make_url(url).set(username=role, password=db_passwords[role]).render_as_string(hide_password=False)

    password = os.environ.get("SEED_DEMO_PASSWORD") or secrets.token_urlsafe(9)
    admin_engine = make_engine(url)
    with admin_engine.begin() as conn:
        for sql in DEMO_ROWS:
            conn.execute(text(sql + " ON CONFLICT DO NOTHING"))
        conn.execute(text("UPDATE app.users SET password_hash = :h WHERE role <> 'customer'"),
                     {"h": hash_password(password)})
    admin_engine.dispose()

    engine = make_engine(as_role("app"))  # the same restricted login the API uses
    config = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(engine), PgAuditWriter(engine))
    for key, value in DEMO_CONFIG.items():
        config.set(key, value, "local_demo", "demo values")
    ticket = tk.create_ticket(engine, "c-1", "a2", "Chiller not cooling (demo)", "high")  # a2: chat stays free on a1
    tk.triage(engine, ticket["ticket_id"])
    tk.route_by_cost(engine, ticket["ticket_id"], 100.0, 2.0, DEMO_CONFIG["approval.cost_threshold"],
                     DEMO_CONFIG["approval.timer_minutes_by_priority"])
    offer = tk.make_offer(engine, ticket["ticket_id"], DEMO_CONFIG["offer.expiry_minutes"])

    print("\nDEMO DATA IS READY")
    print(f"ticket: {ticket['ticket_id']}   offer: {offer['offer_id']}")
    print(f"customer login : {DEMO_CUSTOMER[0]} + phone {DEMO_CUSTOMER[1]}")
    print("staff logins   : lead@ / engineer@ / admin@example.invalid")
    print(f"staff password : {password}")
    print("try in chat    : SN-DEMO-1 is not cooling, then: yes")
    print(f"API            : http://localhost:{PORT}/docs      stop with Ctrl+C\n", flush=True)

    env = {**os.environ, "APP_PROFILE": "dev", "DATABASE_URL": as_role("app"),
           "DATABASE_URL_INGEST": as_role("ingest"),
           "JWT_SECRET": os.environ.get("JWT_SECRET") or secrets.token_hex(32)}
    try:
        serve(env, engine)
    finally:
        engine.dispose()
        server.cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
