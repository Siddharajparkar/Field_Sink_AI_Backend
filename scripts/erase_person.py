"""Erase one person's data, or clear records older than the retention period.

    uv run python -m scripts.erase_person --who someone@example.com          preview only
    uv run python -m scripts.erase_person --who someone@example.com --yes    erase; this cannot be undone
    uv run python -m scripts.erase_person --expired [--yes]                  older than retention.months

Needs DATABASE_URL, and DATABASE_URL_INGEST when photos are in the knowledge base.
"""
import argparse
import sys

from app.core.deps import get_config_service, get_engine
from app.core.settings import get_settings
from app.db.session import make_engine
from app.modules.privacy import erase
from app.providers import registry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--who", help="user id, contact id, e-mail or phone")
    group.add_argument("--expired", action="store_true", help="records older than retention.months")
    parser.add_argument("--yes", action="store_true", help="really delete (otherwise only a preview)")
    args = parser.parse_args()
    engine, url = get_engine(), get_settings().database_url_ingest
    if engine is None:
        print("DATABASE_URL is not set", file=sys.stderr)
        return 1
    options = {"confirm": args.yes, "blobs": registry.get_adapter("blobstore"),
               "ingest": make_engine(url) if url else None}
    try:
        if args.expired:
            done = erase.expire(engine, int(get_config_service().require("retention.months")), **options)
        else:
            done = erase.erase(engine, args.who, **options)
    except erase.NotFound as exc:
        print(exc, file=sys.stderr)
        return 1
    print("Removed:" if args.yes else "Preview, nothing changed. Would remove:")
    for what, count in done.items() or [("nothing", 0)]:
        print(f"  {what}: {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
