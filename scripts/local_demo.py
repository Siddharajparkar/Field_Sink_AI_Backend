"""Run the whole backend on this laptop with demo data (no Azure, no Docker). For learning and testing only.

    uv run python scripts/local_demo.py            (Python 3.11 or 3.12; pgserver does not support 3.13)

It starts a throwaway PostgreSQL in your user folder (`.fieldserve/full_db`, or FIELDSERVE_DB_DIR), creates the database logins and tables, loads the whole
dataset from fixtures/seed (customers, equipment, fault codes, parts, history, tickets, engineers, users), then starts the API (port 8000) and the job worker, using the same restricted database
logins a real server would use. Ctrl+C stops everything.

Staff password: set SEED_DEMO_PASSWORD, or a new one is made and printed on each start.
The made-up values here are demo values, not decisions: the real cost limit and timers are set by the admin.
"""
import os
import secrets
import socket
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
# Demo values, not decisions. The labour rate comes from the dataset, per product model.
DEMO_CONFIG = {"approval.cost_threshold": 100000, "offer.expiry_minutes": 30, "auth.lockout_minutes": 15,
               "estimate.labour_rate_per_hour": 2200,
               "approval.timer_minutes_by_priority": {"critical": 15, "high": 60, "medium": 240, "low": 480}}
# The dataset marks its made-up phone numbers with this; removed locally so that they can be typed.
PHONE_PREFIX = "PLACEHOLDER-"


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


def recover_database(bin_dir: Path, folder: Path) -> None:
    """Bring a database that was cut off (window closed, process killed) back to a clean state.

    pgserver waits only 10 seconds and keeps the log inside the database folder; on Windows the recovery then
    stumbles over that open log file and needs much longer. Recover here first, with the log outside.
    """
    if not (folder / "PG_VERSION").exists():
        return

    def run(tool: str, *args: str, **kwargs):
        return subprocess.run([str(bin_dir / tool), "-D", str(folder), *args], check=False, **kwargs)

    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if run("pg_ctl", "status", **quiet).returncode == 0:
        return  # already running: it is reused
    state = run("pg_controldata", capture_output=True, text=True).stdout
    if any(line.startswith("Database cluster state:") and line.rstrip().endswith("shut down") for line in state.splitlines()):
        return
    print("The last run did not stop cleanly; repairing the database (up to two minutes)...", flush=True)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    log = folder.parent / f"{folder.name}-recovery.log"
    # no pipes: the server process would keep them open and this call would never return
    if run("pg_ctl", "-w", "-t", "120", "-o", f"-h 127.0.0.1 -p {port}", "-l", str(log), "start", **quiet).returncode != 0:
        raise SystemExit(f"The database could not be repaired, see {log}. To start afresh, delete {folder}.")
    run("pg_ctl", "-w", "-m", "fast", "stop", **quiet)


def main() -> int:
    try:
        import pgserver

        from app.core.passwords import hash_password
    except ModuleNotFoundError:
        print("pgserver is missing. Use Python 3.11 or 3.12 and run: uv sync --frozen --python 3.12", file=sys.stderr)
        return 1
    # outside the project: a cloud-sync folder (OneDrive) can damage a running database
    folder = Path(os.environ.get("FIELDSERVE_DB_DIR") or Path.home() / ".fieldserve" / "full_db")
    folder.parent.mkdir(parents=True, exist_ok=True)
    recover_database(Path(pgserver.__file__).parent / "pginstall" / "bin", folder)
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
    from app.db.session import make_engine
    from scripts.seed import run as seed

    def as_role(role: str) -> str:
        return make_url(url).set(username=role, password=db_passwords[role]).render_as_string(hide_password=False)

    password = os.environ.get("SEED_DEMO_PASSWORD") or secrets.token_urlsafe(9)
    os.environ["SEED_DEMO_PASSWORD"] = password
    print("Loading the dataset (about a minute the first time)...", flush=True)
    seed.run(url=url, quiet=True)
    admin_engine = make_engine(url)
    with admin_engine.begin() as conn:
        conn.execute(text("UPDATE app.users SET phone = replace(phone, :p, '')"), {"p": PHONE_PREFIX})
        hashed = hash_password(password)  # the seed only sets it on the first load
        conn.execute(text("UPDATE app.users SET password_hash = :h WHERE role <> 'customer'"), {"h": hashed})
        customer = conn.execute(text("SELECT u.email, u.phone, a.serial_no FROM app.users u "
                                     "JOIN svc.customer_contacts c USING (contact_id) "
                                     "JOIN svc.sites s ON s.customer_id = c.customer_id JOIN svc.assets a USING (site_id) "
                                     "WHERE u.role = 'customer' ORDER BY u.user_id, a.serial_no LIMIT 1")).one()
        lead = conn.execute(text("SELECT email FROM app.users WHERE role = 'lead'")).scalar_one()
        engineer = conn.execute(text("SELECT email FROM app.users WHERE role = 'engineer' ORDER BY user_id LIMIT 1")).scalar_one()
        counts = conn.execute(text("SELECT (SELECT count(*) FROM svc.customers), (SELECT count(*) FROM svc.assets), "
                                   "(SELECT count(*) FROM svc.tickets), (SELECT count(*) FROM app.users)")).one()
    admin_engine.dispose()

    engine = make_engine(as_role("app"))  # the same restricted login the API uses
    config = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(engine), PgAuditWriter(engine))
    for key, value in DEMO_CONFIG.items():
        config.set(key, value, "local_demo", "demo values")

    print("\nDEMO DATA IS READY")
    print(f"customers {counts[0]}, assets {counts[1]}, tickets {counts[2]}, users {counts[3]}")
    print(f"customer login : {customer.email}   phone: {customer.phone}")
    print(f"lead login     : {lead}")
    print(f"engineer login : {engineer}   (all 17 engineers share the password)")
    print(f"staff password : {password}")
    print("try in chat    : 64DV-0825 is not working, it shows error E202   (then: yes)")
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
