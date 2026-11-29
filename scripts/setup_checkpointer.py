"""Create the LangGraph checkpoint tables in schema app. Run once with the admin login.

    DATABASE_URL=<admin connection string>  python scripts/setup_checkpointer.py

Safe to run twice. Nothing secret is printed.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main() -> int:
    url = os.environ.get("DATABASE_URL")
    if not url:
        print("Missing environment variable: DATABASE_URL", file=sys.stderr)
        return 1
    from app.modules.agents.checkpointer import postgres_checkpointer

    with postgres_checkpointer(url, setup=True):
        pass
    print("OK: checkpoint tables are ready in schema app.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
