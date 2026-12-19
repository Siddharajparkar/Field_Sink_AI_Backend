"""Answer check: are the Copilot's answers built from the retrieved passages? Changes nothing.

    python scripts/eval_answers.py                      (the built-in local database, started and stopped here)
    DATABASE_URL=... python scripts/eval_answers.py     (your own database, with the manuals loaded)
Options: --limit 10 (the first ten questions), --split dev|test, --save report.json,
         --tracking-days 7 (only show how the answer verifier did in the last 7 days, from the trace rows).
Run it with the real model and embedder (ADAPTERS__LLM=azure, ADAPTERS__EMBEDDER=azure) for real numbers. Each question
costs about two model calls (the answer and the judge).
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.deps import get_engine, reset_deps
from app.core.settings import get_settings
from app.modules.retrieval import answer_quality, quality
from app.providers import registry


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--split", choices=["dev", "test"])
    parser.add_argument("--save", help="write the full report to this JSON file")
    parser.add_argument("--tracking-days", type=int, help="only show the verifier counts of the last N days")
    args = parser.parse_args()

    server = None
    if not os.environ.get("DATABASE_URL"):  # the built-in database of `python -m app`
        from scripts import localdb

        folder = Path(os.environ.get("FIELDSERVE_DB_DIR") or Path.home() / ".fieldserve" / "full_db")
        if (folder / "postmaster.pid").exists():
            print("The local database is in use (is `python -m app` running?). Stop it first, or set DATABASE_URL.",
                  file=sys.stderr)
            return 1
        server, env, _info = localdb.start()
        os.environ.update(env)
        get_settings.cache_clear()
        reset_deps()
    try:
        engine = get_engine()
        if args.tracking_days:
            print(json.dumps(answer_quality.tracked(engine, args.tracking_days), indent=1))
            return 0
        questions = quality.load_questions(limit=args.limit, split=args.split)
        report = answer_quality.evaluate(engine, registry.get_adapter("embedder"), registry.get_adapter("llm"),
                                         questions)
    finally:
        if server is not None:
            server.cleanup()
    print(answer_quality.summary(report))
    print("model:", registry.selected().get("llm"))
    for row in report["rows"]:
        mark = "ok  " if row["status"] == "answered" and not row["problems"] and row["faithful"] else (
            "none" if row["status"] == "no_source" else "FLAG")
        print(f"  {mark} {row['ticket_id']}  {row['question'][:60]}")
    if args.save:
        Path(args.save).write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("saved", args.save)
    return 0


if __name__ == "__main__":
    sys.exit(main())
