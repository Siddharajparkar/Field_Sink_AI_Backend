"""Seed the database from fixtures/seed/*.json (C7). Safe to run any number of times.

    python -m scripts.seed                      # every step, in order
    python -m scripts.seed catalogue engineers_users
    python -m scripts.seed --dry-run            # run everything, report, then roll back
    python -m scripts.seed --list

Steps: catalogue (151), installed_base (152), engineers_users (153), work_orders_history (154),
labelled_tickets (156). Each step runs in its own transaction (--dry-run: one transaction, rolled back). Rows are inserted or updated, never deleted.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import psycopg

from .config import SeedConfig, Step, load_config
from .loader import SeedError, TableResult, upsert
from .passwords import demo_password, get_hasher

LOCK_KEY = "fieldserve-seed"


def load_fixture(cfg: SeedConfig, step: Step) -> dict[str, list[dict[str, Any]]]:
    path: Path = cfg.fixtures_dir / step.file
    data = json.loads(path.read_text(encoding="utf-8"))
    missing = [t for t in step.order if t not in data]
    if missing:
        raise SeedError(f"{path.name} has no data for {missing}. Rebuild with scripts.seed.build_fixtures.")
    return data


def _with_passwords(cfg: SeedConfig, users: list[dict[str, Any]], warnings: list[str]) -> list[dict[str, Any]]:
    du = cfg.raw["demo_users"]
    password = demo_password(du)
    if password is None:
        warnings.append(f"{du['password_env']} is not set: staff demo users are created without a password.")
        return users
    hasher = get_hasher(du)
    staff = set(du["staff_roles"])
    column = du["password_column"]
    return [{**u, column: hasher(password)} if u["role"] in staff else u for u in users]


def run_step(conn: psycopg.Connection, cfg: SeedConfig, step: Step, warnings: list[str]) -> list[TableResult]:
    data = load_fixture(cfg, step)
    strict = bool(cfg.raw["database"]["strict_columns"])
    password_column = cfg.raw["demo_users"]["password_column"]
    results = []
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (LOCK_KEY,))
        cur.execute(f"SET LOCAL statement_timeout = {int(cfg.raw['database']['statement_timeout_ms'])}")
        for table in step.order:
            rows = data[table]
            insert_only: frozenset[str] = frozenset()
            if table == "app.users":
                rows = _with_passwords(cfg, rows, warnings)
                insert_only = frozenset({password_column})  # a rerun never resets a password
            res = upsert(cur, table, rows, required=table in step.required, strict=strict, insert_only=insert_only)
            if res.skipped_table:
                warnings.append(f"{table}: table not in the migration, skipped (optional).")
            if res.skipped_columns:
                warnings.append(f"{table}: migration has no column(s) {', '.join(res.skipped_columns)}; skipped.")
            results.append(res)
    return results


def run(step_names: list[str] | None = None, *, dry_run: bool = False, cfg: SeedConfig | None = None,
        url: str | None = None, quiet: bool = False) -> dict[str, list[TableResult]]:
    cfg = cfg or load_config()
    steps = [cfg.step(n) for n in step_names] if step_names else cfg.steps
    warnings: list[str] = []
    out: dict[str, list[TableResult]] = {}
    with psycopg.connect(url or cfg.database_url()) as conn:
        for step in steps:
            try:
                out[step.name] = run_step(conn, cfg, step, warnings)
            except Exception:
                conn.rollback()
                raise
            if not dry_run:
                conn.commit()
        if dry_run:  # all steps ran in one transaction, so later steps saw earlier rows; now undo it all
            conn.rollback()
    if not quiet:
        _report(out, warnings, dry_run)
    return out


def backfill_qualifications(url: str) -> int:
    """For a database filled before migration 0009: adds certificates and fills empty engineer fields.
    Nothing that already has a value is changed. Returns the number of certificates now held."""
    cfg = load_config()
    data = load_fixture(cfg, cfg.step("engineers_users"))
    with psycopg.connect(url) as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (LOCK_KEY,))
        cur.execute("SELECT engineer_id FROM svc.engineers")
        known = {r[0] for r in cur.fetchall()}
        upsert(cur, "svc.certifications", data["svc.certifications"], required=True, strict=False)
        held = [r for r in data["svc.engineer_certifications"] if r["engineer_id"] in known]
        upsert(cur, "svc.engineer_certifications", held, required=True, strict=False)
        cur.executemany(
            "UPDATE svc.engineers SET role = coalesce(role, %(role)s), level = coalesce(level, %(level)s), "
            "years_experience = coalesce(years_experience, %(years_experience)s) WHERE engineer_id = %(engineer_id)s",
            data["svc.engineers"])
    return len(held)


def backfill_history_engineers(url: str) -> int:
    """For a database filled before migration 0020: names the engineer of each earlier repair, so "Fixed before" shows
    who did it. Only an empty engineer is filled, and only with an engineer the database knows. Returns the rows filled."""
    cfg = load_config()
    rows = [{"history_id": r["history_id"], "engineer_id": r["engineer_id"]}
            for r in load_fixture(cfg, cfg.step("work_orders_history"))["svc.work_orders_history"] if r.get("engineer_id")]
    with psycopg.connect(url) as conn, conn.cursor() as cur:
        cur.executemany(
            "UPDATE svc.work_orders_history h SET engineer_id = %(engineer_id)s WHERE h.history_id = %(history_id)s "
            "AND h.engineer_id IS NULL AND EXISTS (SELECT 1 FROM svc.engineers e WHERE e.engineer_id = %(engineer_id)s)", rows)
        cur.execute("SELECT count(*) FROM svc.work_orders_history WHERE engineer_id IS NOT NULL")
        return cur.fetchone()[0]


def backfill_required_certificates(url: str) -> None:
    """For a database filled before migration 0010: fills the empty certificate lists of the root causes."""
    cfg = load_config()
    rows = [r for r in load_fixture(cfg, cfg.step("catalogue"))["svc.root_causes"] if r.get("required_certs")]
    with psycopg.connect(url) as conn, conn.cursor() as cur:
        cur.executemany("UPDATE svc.root_causes SET required_certs = coalesce(required_certs, %(required_certs)s) "
                        "WHERE root_cause_id = %(root_cause_id)s", rows)


def _report(out: dict[str, list[TableResult]], warnings: list[str], dry_run: bool) -> None:
    print(f"{'step':<20} {'table':<30} {'rows':>6} {'inserted':>9} {'updated':>8} {'unchanged':>10}")
    for step, results in out.items():
        for r in results:
            if r.skipped_table:
                print(f"{step:<20} {r.table:<30} {'(skipped: table missing)':>36}")
            else:
                print(f"{step:<20} {r.table:<30} {r.rows:>6} {r.inserted:>9} {r.updated:>8} {r.unchanged:>10}")
    for w in dict.fromkeys(warnings):
        print(f"WARNING: {w}")
    if dry_run:
        print("Dry run: every change was rolled back.")


def main(argv: list[str] | None = None) -> None:
    cfg = load_config()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("steps", nargs="*", help="step names (default: all)")
    parser.add_argument("--dry-run", action="store_true", help="roll back after reporting")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    parser.add_argument("--backfill", action="store_true",
                        help="fill values that databases loaded by an older release lack (safe to repeat), then exit")
    args = parser.parse_args(argv)
    if args.backfill:
        print(f"earlier repairs with an engineer: {backfill_history_engineers(cfg.database_url())}")
        return
    if args.list:
        for s in cfg.steps:
            print(f"{s.name:<20} task {s.task:<4} {s.file:<26} {', '.join(s.order)}")
        return
    try:
        run(args.steps or None, dry_run=args.dry_run, cfg=cfg)
    except SeedError as exc:
        raise SystemExit(f"seed failed: {exc}") from None
