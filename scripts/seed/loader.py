"""Idempotent upsert of fixture rows into PostgreSQL.

Each table loads with one statement:

    INSERT INTO t (cols) SELECT cols FROM jsonb_populate_recordset(NULL::t, $rows)
    ON CONFLICT (pk) DO UPDATE SET ... WHERE (t.cols) IS DISTINCT FROM (excluded.cols)
    RETURNING (xmax = 0)

so PostgreSQL converts the JSON to the table's own column types, a second run touches no row, and the
result says how many rows were inserted, updated and left unchanged. Rows are never deleted.

Columns come from the live table, not from this code: a fixture column the migration does not have is
skipped (and reported) unless strict mode is on, and a table column the fixtures do not fill keeps its default.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb


@dataclass
class TableResult:
    table: str
    rows: int = 0
    inserted: int = 0
    updated: int = 0
    skipped_table: bool = False
    skipped_columns: list[str] = field(default_factory=list)

    @property
    def unchanged(self) -> int:
        return self.rows - self.inserted - self.updated


class SeedError(RuntimeError):
    pass


def _split(table: str) -> tuple[str, str]:
    schema, _, name = table.partition(".")
    if not name:
        raise SeedError(f"table name must be schema-qualified: {table!r}")
    return schema, name


def table_exists(cur: psycopg.Cursor, table: str) -> bool:
    cur.execute("SELECT to_regclass(%s) IS NOT NULL", (table,))
    return bool(cur.fetchone()[0])


def writable_columns(cur: psycopg.Cursor, table: str) -> list[str]:
    schema, name = _split(table)
    cur.execute(
        """SELECT column_name FROM information_schema.columns
           WHERE table_schema = %s AND table_name = %s
             AND is_generated = 'NEVER' AND coalesce(identity_generation, '') <> 'ALWAYS'
           ORDER BY ordinal_position""",
        (schema, name),
    )
    return [r[0] for r in cur.fetchall()]


def primary_key(cur: psycopg.Cursor, table: str) -> list[str]:
    cur.execute(
        """SELECT a.attname FROM pg_index i
           JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY (i.indkey)
           WHERE i.indrelid = %s::regclass AND i.indisprimary
           ORDER BY array_position(i.indkey, a.attnum)""",
        (table,),
    )
    return [r[0] for r in cur.fetchall()]


def _ordered_keys(rows: Iterable[dict[str, Any]]) -> list[str]:
    keys: dict[str, None] = {}
    for row in rows:
        keys.update(dict.fromkeys(row))
    return list(keys)


def upsert(
    cur: psycopg.Cursor,
    table: str,
    rows: list[dict[str, Any]],
    *,
    required: bool,
    strict: bool,
    insert_only: frozenset[str] = frozenset(),
) -> TableResult:
    result = TableResult(table, rows=len(rows))
    if not table_exists(cur, table):
        if required:
            raise SeedError(f"{table} does not exist. Apply the Alembic migration first.")
        result.skipped_table = True
        return result
    if not rows:
        return result

    db_cols = writable_columns(cur, table)
    pk = primary_key(cur, table)
    if not pk:
        raise SeedError(f"{table} has no primary key, so the seed cannot be idempotent.")
    wanted = _ordered_keys(rows)
    cols = [c for c in wanted if c in db_cols]
    result.skipped_columns = [c for c in wanted if c not in db_cols]
    if result.skipped_columns and strict:
        raise SeedError(f"{table}: migration has no column(s) {result.skipped_columns} (strict_columns = true)")
    missing_pk = [c for c in pk if c not in cols]
    if missing_pk:
        raise SeedError(f"{table}: fixtures do not fill primary key column(s) {missing_pk}")

    schema, name = _split(table)
    ident = sql.Identifier(schema, name)
    col_list = sql.SQL(", ").join(map(sql.Identifier, cols))
    updatable = [c for c in cols if c not in pk and c not in insert_only]
    if updatable:
        target = sql.SQL(", ").join(sql.SQL("{c} = excluded.{c}").format(c=sql.Identifier(c)) for c in updatable)
        cur_vals = sql.SQL(", ").join(sql.SQL("t.{c}").format(c=sql.Identifier(c)) for c in updatable)
        new_vals = sql.SQL(", ").join(sql.SQL("excluded.{c}").format(c=sql.Identifier(c)) for c in updatable)
        on_conflict = sql.SQL("DO UPDATE SET {target} WHERE ROW({cur}) IS DISTINCT FROM ROW({new})").format(
            target=target, cur=cur_vals, new=new_vals)
    else:
        on_conflict = sql.SQL("DO NOTHING")

    stmt = sql.SQL(
        "INSERT INTO {t} AS t ({cols}) SELECT {cols} FROM jsonb_populate_recordset(NULL::{t}, %s) "
        "ON CONFLICT ({pk}) {on_conflict} RETURNING (xmax = 0) AS inserted"
    ).format(t=ident, cols=col_list, pk=sql.SQL(", ").join(map(sql.Identifier, pk)), on_conflict=on_conflict)

    payload = [{c: row.get(c) for c in cols} for row in rows]
    cur.execute(stmt, (Jsonb(payload, dumps=lambda o: json.dumps(o, ensure_ascii=False)),))
    flags = [r[0] for r in cur.fetchall()]
    result.inserted = sum(flags)
    result.updated = len(flags) - result.inserted
    return result
