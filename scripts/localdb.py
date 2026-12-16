"""The local database of a development machine: a PostgreSQL in the user folder, started by the server itself.

First start: creates it, makes the database logins and tables and loads the dataset in fixtures/seed. Later starts
only apply new migrations, so what you did in the app is kept. Nothing here is used when DATABASE_URL is set.
"""
import json
import os
import secrets
import socket
import subprocess
import sys
from pathlib import Path

import psycopg
from sqlalchemy import text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
# Demo values for a laptop, not decisions; the lead changes them in the app. Set only on the first load.
DEMO_CONFIG = {"approval.cost_threshold": 100000, "offer.expiry_minutes": 30, "auth.lockout_minutes": 15,
               "estimate.labour_rate_per_hour": 2200, "flags.learning_enabled": True,
               "approval.timer_minutes_by_priority": {"critical": 15, "high": 60, "medium": 240, "low": 480}}
PHONE_PREFIX = "PLACEHOLDER-"  # the dataset marks its made-up numbers with this; removed so they can be typed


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
    if any(line.startswith("Database cluster state:") and line.rstrip().endswith("shut down")
           for line in state.splitlines()):
        return
    print("The last run did not stop cleanly; repairing the database (up to two minutes)...", flush=True)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    log = folder.parent / f"{folder.name}-recovery.log"
    # no pipes: the server process would keep them open and this call would never return
    if run("pg_ctl", "-w", "-t", "120", "-o", f"-h 127.0.0.1 -p {port}", "-l", str(log), "start",
           **quiet).returncode != 0:
        raise SystemExit(f"The database could not be repaired, see {log}. To start afresh, delete {folder}.")
    run("pg_ctl", "-w", "-m", "fast", "stop", **quiet)


def _secrets(file: Path) -> dict:
    """Database passwords, login signing key and staff password, kept between starts (outside the project)."""
    saved = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    from scripts import db_init

    saved.setdefault("db", {})
    for role in db_init.ROLES:
        saved["db"].setdefault(role, secrets.token_hex(16))
    saved.setdefault("jwt", secrets.token_hex(32))
    saved.setdefault("staff_password", secrets.token_urlsafe(9))
    if os.environ.get("SEED_DEMO_PASSWORD"):
        saved["staff_password"] = os.environ["SEED_DEMO_PASSWORD"]
    file.write_text(json.dumps(saved), encoding="utf-8")
    return saved


def start(reseed: bool = False):
    """Returns (the running server, the environment the application needs, the sign-in details to show)."""
    try:
        import pgserver
    except ModuleNotFoundError:
        print("The local database needs Python 3.11 or 3.12: uv sync --python 3.12", file=sys.stderr)
        raise SystemExit(1) from None
    from app.core.passwords import hash_password
    from scripts import db_init

    # outside the project: a cloud-sync folder (OneDrive) can damage a running database
    folder = Path(os.environ.get("FIELDSERVE_DB_DIR") or Path.home() / ".fieldserve" / "full_db")
    folder.parent.mkdir(parents=True, exist_ok=True)
    keys = _secrets(folder.parent / f"{folder.name}.secrets.json")
    print("Starting the database...", flush=True)
    recover_database(Path(pgserver.__file__).parent / "pginstall" / "bin", folder)
    server = pgserver.get_server(folder, cleanup_mode="stop")
    url = server.get_uri()

    def as_role(role: str) -> str:
        return make_url(url).set(username=role, password=keys["db"][role]).render_as_string(hide_password=False)

    with psycopg.connect(url, autocommit=True) as conn:
        for stmt in db_init.statements(keys["db"]):
            conn.execute(stmt)
    done = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT,
                          env={**os.environ, "DATABASE_URL": url}, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        server.cleanup()
        raise SystemExit("Creating the tables failed:\n" + done.stderr[-1500:])

    from app.core.audit.pg import PgAuditWriter
    from app.core.config_service import PgConfigStore, build_config_service
    from app.db.session import make_engine

    admin = make_engine(url)
    try:
        with admin.connect() as conn:
            empty = conn.execute(text("SELECT count(*) FROM svc.customers")).scalar() == 0
        if empty or reseed:
            from scripts.seed import run as seed

            print("Loading the dataset (about a minute)...", flush=True)
            os.environ["SEED_DEMO_PASSWORD"] = keys["staff_password"]
            seed.run(url=url, quiet=True)
            with admin.begin() as conn:
                conn.execute(text("UPDATE app.users SET phone = replace(phone, :p, '')"), {"p": PHONE_PREFIX})
        with admin.begin() as conn:
            conn.execute(text("UPDATE app.users SET password_hash = :h WHERE role <> 'customer'"),
                         {"h": hash_password(keys["staff_password"])})
            customer = conn.execute(text(
                "SELECT u.email, u.phone, a.serial_no FROM app.users u "
                "JOIN svc.customer_contacts c USING (contact_id) JOIN svc.sites s ON s.customer_id = c.customer_id "
                "JOIN svc.assets a USING (site_id) WHERE u.role = 'customer' ORDER BY u.user_id, a.serial_no "
                "LIMIT 1")).one()
            lead = conn.execute(text("SELECT email FROM app.users WHERE role = 'lead' ORDER BY user_id")).scalar()
            engineer = conn.execute(text(
                "SELECT email FROM app.users WHERE role = 'engineer' ORDER BY user_id")).scalar()
            counts = conn.execute(text(
                "SELECT (SELECT count(*) FROM svc.customers), (SELECT count(*) FROM svc.assets), "
                "(SELECT count(*) FROM svc.tickets), (SELECT count(*) FROM app.users)")).one()
    finally:
        admin.dispose()

    app_engine = make_engine(as_role("app"))
    config = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(app_engine),
                                  PgAuditWriter(app_engine))
    for key, value in DEMO_CONFIG.items():
        if config.get(key) is None:  # never overwrite what the lead has set
            config.set(key, value, "localdb", "demo values")
    app_engine.dispose()

    env = {"DATABASE_URL": as_role("app"), "DATABASE_URL_INGEST": as_role("ingest"), "JWT_SECRET": keys["jwt"],
           "RUN_WORKER": "true"}
    for name, value in (("ADAPTERS__GUARD", "local"), ("ADAPTERS__BLOBSTORE", "local")):
        if not os.environ.get(name):
            env[name] = value
    info = (f"customers {counts[0]}, equipment {counts[1]}, tickets {counts[2]}, users {counts[3]}\n"
            f"customer login : {customer.email}   phone: {customer.phone}\n"
            f"lead login     : {lead}\n"
            f"engineer login : {engineer}\n"
            f"staff password : {keys['staff_password']}\n"
            f"try in chat    : {customer.serial_no} is not working")
    return server, env, info
