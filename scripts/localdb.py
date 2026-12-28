"""The local database of a development machine: a PostgreSQL in the user folder, started by the server itself.

First start: creates it, makes the database logins and tables and loads the dataset in fixtures/seed. Later starts
only apply new migrations, so what you did in the app is kept. With ADMIN_DATABASE_URL set, the same preparation runs on your own PostgreSQL instead (start_external).
"""
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy import text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
# Demo values for a laptop, not decisions; the lead changes them in the app. Set only on the first load.
DEMO_CONFIG = {"approval.cost_threshold": 100000, "auth.lockout_minutes": 15,
               "estimate.labour_rate_per_hour": 2200, "flags.learning_enabled": True,
               "approval.timer_minutes_by_priority": {"critical": 15, "high": 60, "medium": 240, "low": 480}}
# The passkey step is switched off for now: at every start a stored value other than "off" is set back to "off" (the
# change is audited). To let the lead's choice stand again, set this to None.
PASSKEY_MODE_AT_START = "off"
PHONE_PREFIX = "PLACEHOLDER-"  # the dataset marks its made-up numbers with this; removed so they can be typed


def apply_demo_config(config, store) -> None:
    """Demo values for what was never stored. A default is not a choice (learning is off by default), so it is
    the stored values that count: what the lead has set stays."""
    stored = store.load_all()
    for key, value in DEMO_CONFIG.items():
        if key not in stored:
            config.set(key, value, "localdb", "demo values")
    if PASSKEY_MODE_AT_START and config.get("auth.passkey_mode") != PASSKEY_MODE_AT_START:
        config.set("auth.passkey_mode", PASSKEY_MODE_AT_START, "localdb", "passkey step switched off for now")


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


def prepare(url: str, keys: dict, reseed: bool, reset_passwords: bool) -> tuple[dict, str]:
    """Tables, data, config values and knowledge. Safe to run again: nothing is duplicated or wiped."""
    from app.core.passwords import hash_password
    from app.modules.kb_admin.ingest import load_fault_records
    from app.providers import registry

    def as_role(role: str) -> str:
        return make_url(url).set(username=role, password=keys["db"][role]).render_as_string(hide_password=False)

    done = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT,
                          env={**os.environ, "DATABASE_URL": url}, capture_output=True, text=True, check=False)
    if done.returncode != 0:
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
        with admin.connect() as conn:
            no_certificates = conn.execute(text("SELECT count(*) FROM svc.certifications")).scalar() == 0
        if no_certificates:  # a database that was filled before these tables existed
            from scripts.seed.run import backfill_qualifications

            backfill_qualifications(url)
        with admin.connect() as conn:
            no_lists = conn.execute(text(
                "SELECT count(*) FROM svc.root_causes WHERE required_certs IS NOT NULL")).scalar() == 0
        if no_lists:
            from scripts.seed.run import backfill_required_certificates

            backfill_required_certificates(url)
        with admin.connect() as conn:
            unnamed = conn.execute(text("SELECT count(*) FROM svc.work_orders_history WHERE engineer_id IS NULL")).scalar()
        if unnamed:  # earlier repairs loaded before migration 0020 do not say who did them
            from scripts.seed.run import backfill_history_engineers

            backfill_history_engineers(url)
        with admin.begin() as conn:  # on your own server a password that is already set is left alone
            # a hash the auth module cannot read (the old seed fallback wrote base64) is replaced as well
            conn.execute(text("UPDATE app.users SET password_hash = :h WHERE active "
                              "AND (:reset OR password_hash IS NULL "
                              "OR password_hash !~ '^scrypt[$][0-9]+[$][0-9]+[$][0-9]+[$][0-9a-f]+[$][0-9a-f]+$')"),
                         {"h": hash_password(keys["staff_password"]), "reset": reset_passwords})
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
        from app.core.fixtures import load as seed_file
        from app.modules.auth.pg_store import load_permissions

        load_permissions(admin, seed_file("roles"))
        added = load_fault_records(admin, as_role("ingest"), registry.get_adapter("embedder"))
        if added:
            print(f"Knowledge base: added {added} fault record(s) from the database.", flush=True)
    finally:
        admin.dispose()

    app_engine = make_engine(as_role("app"))
    config = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(app_engine),
                                  PgAuditWriter(app_engine))
    apply_demo_config(config, PgConfigStore(app_engine))
    if empty:  # only the first load: an existing database keeps its tickets as they are
        from scripts.seed import sample_states

        moved = sample_states.apply(app_engine, float(config.get("approval.cost_threshold")))
        if moved:
            print(f"Sample tickets moved: {moved}", flush=True)
        with app_engine.begin() as conn:  # the history starts after the sample data
            conn.execute(text("DELETE FROM app.audit_log WHERE action LIKE 'change.%'"))
    app_engine.dispose()

    env = {"DATABASE_URL": as_role("app"), "DATABASE_URL_INGEST": as_role("ingest"), "RUN_WORKER": "true"}
    for name, value in (("ADAPTERS__GUARD", "local"), ("ADAPTERS__BLOBSTORE", "local")):
        if not os.environ.get(name):
            env[name] = value
    info = (f"customers {counts[0]}, equipment {counts[1]}, tickets {counts[2]}, users {counts[3]}\n"
            f"customer login : {customer.email} or {customer.phone}  (same password as staff)\n"
            f"lead login     : {lead}\n"
            f"engineer login : {engineer}\n"
            f"demo password  : {keys['staff_password'] if reset_passwords else '(SEED_DEMO_PASSWORD)'}\n"
            f"try in chat    : {customer.serial_no} is not working")
    return env, info


NEEDED = ("APP_DB_PASSWORD", "AGENT_DB_PASSWORD", "WORKER_DB_PASSWORD", "INGEST_DB_PASSWORD",
          "MIGRATOR_DB_PASSWORD", "JWT_SECRET", "SEED_DEMO_PASSWORD")


def load_env_file(file: Path = ROOT / ".env") -> None:
    """NAME=value lines of .env become environment variables. What is already set wins."""
    if not file.exists():
        return
    for line in file.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        name, value = name.strip(), value.split(" #")[0].strip().strip('"\'')
        if sep and value and not name.startswith("#"):
            os.environ.setdefault(name, value)


@contextmanager
def as_system() -> Iterator[None]:
    """Every connection opened inside says it acts for the system (app.role = system).

    The tables force row-level security even on their owner. On the built-in database the admin is a superuser and
    skips the policies, but on a managed server (Azure Database for PostgreSQL) the admin login is not, so the seed
    and set-up statements would be refused ("new row violates row-level security policy"). PGOPTIONS reaches every
    libpq connection, the Alembic subprocess too. It is removed again before the server starts, so no request ever
    runs with it.
    """
    before = os.environ.get("PGOPTIONS")
    os.environ["PGOPTIONS"] = f"{before} -c app.role=system" if before else "-c app.role=system"
    try:
        yield
    finally:
        if before is None:
            os.environ.pop("PGOPTIONS", None)
        else:
            os.environ["PGOPTIONS"] = before


def start_external(reseed: bool = False) -> tuple[dict, str]:
    """Your own PostgreSQL: ADMIN_DATABASE_URL names it. Creates the database and logins when they are missing."""
    from scripts import db_init

    missing = [n for n in NEEDED if not os.environ.get(n)]
    if missing:
        raise SystemExit("Not set in .env: " + ", ".join(missing) + "\nAdd them (see .env.example) and start again.")
    admin_url = make_url(os.environ["ADMIN_DATABASE_URL"]).set(drivername="postgresql")
    name = admin_url.database
    if not name or name == "postgres":
        raise SystemExit("ADMIN_DATABASE_URL must end with the name of the application database, "
                         "for example .../fieldserve")

    def plain(url) -> str:
        return url.render_as_string(hide_password=False)

    try:
        with psycopg.connect(plain(admin_url.set(database="postgres")), autocommit=True, connect_timeout=10) as conn:
            if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone():
                print(f"Creating the database {name}...", flush=True)
                conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    except psycopg.OperationalError as exc:
        raise SystemExit("Cannot reach PostgreSQL with ADMIN_DATABASE_URL. Is the server running and the login "
                         f"right?\n{str(exc).strip().splitlines()[0]}") from None
    keys = {"db": {role: os.environ[db_init.password_var(role)] for role in db_init.ROLES},
            "staff_password": os.environ["SEED_DEMO_PASSWORD"]}
    try:
        with psycopg.connect(plain(admin_url), autocommit=True) as conn:
            for stmt in db_init.statements(keys["db"]):
                conn.execute(stmt)
    except psycopg.Error as exc:
        hint = ("The pgvector extension is not installed on this PostgreSQL server."
                if "vector" in str(exc) else "The admin login needs the right to create roles.")
        raise SystemExit(f"Preparing the database failed. {hint}\n{str(exc).strip().splitlines()[0]}") from None
    with as_system():
        return prepare(plain(admin_url), keys, reseed, reset_passwords=False)


def load_corpus(ingest_url: str, ingestion: Path | None = None) -> bool:
    """Load the documents of CORPUS_DIR, or of a `corpus` folder next to the repositories, with the ingestion pipeline (the repository next to this one).
    It skips documents that did not change. A problem is reported and the application still starts."""
    beside = ROOT.parent / "corpus"
    found = str(beside) if (beside / "knowledge_base_metadata.json").is_file() else ""
    corpus = os.environ.get("CORPUS_DIR") or found
    if not corpus:
        return False
    ingestion = ingestion or next((p for p in sorted(ROOT.parent.iterdir())
                                   if (p / "ingest" / "pipeline.py").is_file()), None)
    uv = shutil.which("uv")
    if ingestion is None or uv is None:
        print("CORPUS_DIR is set, but the ingestion repository next to the backend, or uv, was not found. "
              "Documents were not loaded.", flush=True)
        return False
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env.update(DATABASE_URL_INGEST=ingest_url, CORPUS_DIR=corpus,
               EMBEDDER=os.environ.get("ADAPTERS__EMBEDDER") or "fake",
               # its own environment, outside the project folders: never the backend's
               UV_PROJECT_ENVIRONMENT=str(Path.home() / ".fieldserve" / "ingestion-venv"))
    print("Loading the documents in CORPUS_DIR (changed ones only)...", flush=True)
    done = subprocess.run([uv, "run", "--frozen", "--no-dev", "fieldserve-ingest", "run"], cwd=ingestion, env=env,
                          check=False)
    if done.returncode:
        print("Some documents were not loaded (see the lines above). The application starts anyway.", flush=True)
    return done.returncode == 0


def start(reseed: bool = False):
    """Returns (the running server, the environment the application needs, the sign-in details to show)."""
    try:
        import pgserver
    except ModuleNotFoundError:
        print("The local database needs Python 3.11 or 3.12: uv sync --python 3.12", file=sys.stderr)
        raise SystemExit(1) from None
    from scripts import db_init

    # outside the project: a cloud-sync folder (OneDrive) can damage a running database
    folder = Path(os.environ.get("FIELDSERVE_DB_DIR") or Path.home() / ".fieldserve" / "full_db")
    folder.parent.mkdir(parents=True, exist_ok=True)
    keys = _secrets(folder.parent / f"{folder.name}.secrets.json")
    print("Starting the database...", flush=True)
    recover_database(Path(pgserver.__file__).parent / "pginstall" / "bin", folder)
    server = pgserver.get_server(folder, cleanup_mode="stop")
    url = server.get_uri()

    with psycopg.connect(url, autocommit=True) as conn:
        for stmt in db_init.statements(keys["db"]):
            conn.execute(stmt)
    try:
        env, info = prepare(url, keys, reseed, reset_passwords=True)
    except BaseException:
        server.cleanup()
        raise
    env["JWT_SECRET"] = keys["jwt"]
    return server, env, info
