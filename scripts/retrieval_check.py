"""Retrieval check: do the held-out questions find the right document? Changes nothing.

    python scripts/retrieval_check.py                 (the built-in local database, started and stopped here)
    DATABASE_URL=... python scripts/retrieval_check.py  (your own database)
Options: --limit 5 (the first five questions, task 601), --split dev|test, --save report.json,
         --reranker fake|rules|azure (which reranker to try), --compare (no reranker against the rules one)
Run it with the real embedder selected (ADAPTERS__EMBEDDER=azure) for real numbers: the fake one only matches words.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.deps import get_engine, reset_deps
from app.core.settings import get_settings
from app.modules.retrieval import quality
from app.providers import registry


def _reranker(name: str):
    import importlib

    return importlib.import_module(f"app.providers.reranker.{name}").create()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--split", choices=["dev", "test"])
    parser.add_argument("--save", help="write the full report to this JSON file")
    parser.add_argument("--reranker", choices=["fake", "rules", "azure"])
    parser.add_argument("--compare", action="store_true", help="also run without reranking and with the rules")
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
        questions = quality.load_questions(limit=args.limit, split=args.split)
        embedder = registry.get_adapter("embedder")
        chosen = _reranker(args.reranker) if args.reranker else None
        report = quality.check(engine, embedder, questions, reranker=chosen)
        if args.compare:
            report["compare"] = {name: quality.check(engine, embedder, questions, reranker=_reranker(name))
                                 for name in ("fake", "rules")}
    finally:
        if server is not None:
            server.cleanup()
    print(quality.summary(report))
    for name, other in report.get("compare", {}).items():
        other.pop("rows", None)
        print(f"-- reranker {name}: top 3 {other['top3_hit_rate']:.0%}, top 8 {other['top8_hit_rate']:.0%}, "
              f"section {other['section_hit_rate']:.0%}, median {other['median_ms']} ms, "
              f"slowest {other['slowest_ms']} ms")
    print("embedder:", registry.selected().get("embedder"))
    for row in report["rows"]:
        mark = "ok  " if row["top3"] else ("top8" if row["top8"] else "MISS")
        print(f"  {mark} {row['ticket_id']}  {row['question'][:60]:<60} -> {row['expected_doc']} (rank {row['rank']})")
    if args.save:
        Path(args.save).write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("saved", args.save)
    return 0


if __name__ == "__main__":
    sys.exit(main())
