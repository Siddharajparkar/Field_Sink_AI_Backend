"""Start the whole backend with one command:   uv run python -m app

With DATABASE_URL set it uses that database. Without it, on a development machine, it starts its own local one
(scripts/localdb.py) and stops it again when the server stops. The connection pool and the job worker live in the
server (app/main.py). Ctrl+C stops everything.

    PORT=8000           the port
    --reseed            load the dataset in fixtures/seed again (adds rows that are new)
"""
import os
import signal
import sys

import uvicorn


def main(argv: list[str]) -> int:
    from app.core.settings import get_settings

    settings = get_settings()
    server = None
    if not settings.database_url:
        if settings.app_profile == "production":
            raise SystemExit("Production needs DATABASE_URL.")
        from scripts import localdb

        server, env, info = localdb.start(reseed="--reseed" in argv)
        os.environ.update(env)
        get_settings.cache_clear()  # read the settings again, now with the database
        print(f"\nDATABASE IS READY\n{info}\n", flush=True)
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
