"""Queue one `ticket_timers` job (escalate late approvals, expire unanswered offers, close unreviewed jobs).

Run it every few minutes from Windows Task Scheduler or a timer on the VM; the worker
(`python -m app.jobs.runner`) does the work. Needs DATABASE_URL. Prints the job id.

    uv run python scripts/queue_timers.py
"""
import sys

from app.core.deps import get_engine
from app.jobs.runner import enqueue


def main() -> int:
    engine = get_engine()
    if engine is None:
        print("DATABASE_URL is not set", file=sys.stderr)
        return 1
    print(enqueue(engine, "ticket_timers", {}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
