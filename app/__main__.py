"""Start the whole backend with one command:   uv run python -m app

With ADMIN_DATABASE_URL set (in .env) it prepares your own PostgreSQL: database, logins, tables, data. With only
DATABASE_URL set it uses that database as it is. With neither, on a development machine, it starts its own local one
(scripts/localdb.py) and stops it again when the server stops. The connection pool and the job worker live in the
server (app/main.py). Ctrl+C stops everything.

    PORT=8000           the port
    --reseed            load the dataset in fixtures/seed again (adds rows that are new)
    --setup-only        prepare the database (and load CORPUS_DIR), then stop without starting the server.
                        For a server: run it once with ADMIN_DATABASE_URL, then start uvicorn as a service.
"""
import os
import signal
import sys

import uvicorn


def report_learning() -> None:
    """The install check: is the learning loop switched on? (flags.learning_enabled, K5)"""
    try:
        from app.core.deps import get_config_service

        config = get_config_service()
        on = bool(config.get("flags.learning_enabled"))
    except Exception:  # noqa: BLE001  (never stop the start-up for this)
        return
    if on:
        print(f"Learning loop: ON (a case is active after {config.get('learning.min_successes_to_activate')} "
              f"followed successes or {config.get('learning.probation_days')} quiet days)", flush=True)
    else:
        print("Learning loop: OFF. Finished jobs are not learned from. Turn on flags.learning_enabled in Settings.",
              flush=True)


def mark_changed_cases(ingest_url: str) -> None:
    """After the corpus load: learned cases built on a document that changed or was removed become stale."""
    from app.core.deps import get_engine
    from app.modules.kb_admin.service import refresh_stale_cases

    try:
        engine = get_engine()
        stale = refresh_stale_cases(engine, ingest_url) if engine is not None else []
    except Exception as exc:  # noqa: BLE001  (never stop the start-up for this)
        print(f"Could not check learned cases against the documents ({type(exc).__name__}).", flush=True)
        return
    if stale:
        print(f"{len(stale)} learned case(s) marked stale: their documents changed.", flush=True)

def main(argv: list[str]) -> int:
    from app.core.deps import reset_deps
    from app.core.settings import get_settings
    from scripts import localdb

    localdb.load_env_file()
    settings = get_settings()
    server = None
    if os.environ.get("ADMIN_DATABASE_URL"):
        env, info = localdb.start_external(reseed="--reseed" in argv)
        os.environ.update(env)
        get_settings.cache_clear()
        print(f"\nDATABASE IS READY (your PostgreSQL)\n{info}\n", flush=True)
    elif not settings.database_url:
        if settings.app_profile == "production":
            raise SystemExit("Production needs DATABASE_URL.")
        server, env, info = localdb.start(reseed="--reseed" in argv)
        os.environ.update(env)
        get_settings.cache_clear()  # read the settings again, now with the database
        print(f"\nDATABASE IS READY\n{info}\n", flush=True)
    # preparing the database may have built services before the database address was known: forget them
    get_settings.cache_clear()
    reset_deps()
    if os.environ.get("DATABASE_URL_INGEST"):
        localdb.load_corpus(os.environ["DATABASE_URL_INGEST"])
        mark_changed_cases(os.environ["DATABASE_URL_INGEST"])
    report_learning()
    if "--setup-only" in argv:
        if server is not None:
            server.cleanup()
        print("Set-up finished; the server was not started (--setup-only).", flush=True)
        return 0
    port = int(os.environ.get("PORT", "8000"))
    print(f"API: http://localhost:{port}/docs      stop with Ctrl+C\n", flush=True)
    if hasattr(signal, "SIGBREAK"):  # so that Ctrl+Break also reaches the clean-up below
        signal.signal(signal.SIGBREAK, signal.default_int_handler)
    try:
        uvicorn.run("app.main:app", port=port)
    except KeyboardInterrupt:
        pass
    finally:
        if server is not None:
            server.cleanup()  # stops the database
            print("Database stopped.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
