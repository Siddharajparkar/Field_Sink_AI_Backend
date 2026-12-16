"""Build fixtures/*.json (contract C7) from the FieldServe synthetic dataset.

    python -m scripts.seed.build_fixtures --source /path/to/fieldserve_synthetic_data_v3

The dataset's CSVs are typed with the dataset's own schema/01_schema.sql, renamed to the master plan's
table and column names (Part 3.2) and written as JSON. The output is deterministic: the same dataset gives
byte-identical files, so a rebuild shows up in git only when the data really changed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .config import SeedConfig, load_config

Row = dict[str, Any]

# ----------------------------------------------------------------------------------------- source typing

_TYPE_MAP: dict[str, Callable[[str], Any]] = {
    "boolean": lambda v: v.strip().lower() == "true",
    "int": int,
    "integer": int,
    "numeric": lambda v: float(v) if "." in v else int(v),
    "double": float,
    "jsonb": json.loads,
}


def _split_top_level(body: str) -> list[str]:
    parts, depth, cur = [], 0, []
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


def parse_source_types(schema_sql: str) -> dict[str, dict[str, str]]:
    """{'svc.assets': {'run_hours': 'int', ...}} from the dataset's CREATE TABLE statements."""
    sql = re.sub(r"--[^\n]*", "", schema_sql)
    out: dict[str, dict[str, str]] = {}
    for m in re.finditer(r"CREATE TABLE (\w+\.\w+) \(", sql):
        start, depth, i = m.end(), 1, m.end()
        while depth:
            depth += {"(": 1, ")": -1}.get(sql[i], 0)
            i += 1
        cols: dict[str, str] = {}
        for item in _split_top_level(sql[start : i - 1]):
            tokens = item.split()
            if len(tokens) < 2 or tokens[0].upper() in {"PRIMARY", "UNIQUE", "CHECK", "FOREIGN", "CONSTRAINT"}:
                continue
            cols[tokens[0]] = re.sub(r"\(.*", "", tokens[1]).lower()
        out[m.group(1)] = cols
    return out


class Source:
    def __init__(self, root: Path):
        self.root = root
        self.types = parse_source_types((root / "schema" / "01_schema.sql").read_text(encoding="utf-8"))

    def rows(self, table: str) -> list[Row]:
        schema, name = table.split(".")
        types = self.types.get(table, {})
        with (self.root / "csv" / schema / f"{name}.csv").open(encoding="utf-8", newline="") as fh:
            out = []
            for raw in csv.DictReader(fh):
                row: Row = {}
                for col, value in raw.items():
                    if value == "":
                        row[col] = None
                    else:
                        row[col] = _TYPE_MAP.get(types.get(col, "text"), str)(value)
                out.append(row)
            return out

    def fingerprint(self) -> str:
        h = hashlib.sha256()
        for path in sorted((self.root / "csv").rglob("*.csv")):
            h.update(path.relative_to(self.root).as_posix().encode())
            h.update(path.read_bytes())
        return h.hexdigest()


def _rename(row: Row, renames: dict[str, str], drop: tuple[str, ...] = ()) -> Row:
    return {renames.get(k, k): v for k, v in row.items() if k not in drop}


# ----------------------------------------------------------------------------------------- builders


def used_fault_ids(src: Source) -> set[str]:
    """Fault codes the seed data uses: the 300 historical work orders (154) and the 60 new tickets (156).

    The dataset keeps each manual's full fault table (1,097 codes). The catalogue keeps only the codes that a
    work order or a new ticket's label points to, so every fault in the seed has history or an eval case.
    """
    used = {w["fault_id"] for w in src.rows("svc.work_orders") if w["is_historical"] and w["fault_id"]}
    used |= {t["fault_id"] for t in src.rows("svc.tickets") if t["fault_id"]}
    used |= {g["fault_id"] for g in src.rows("eval.ticket_ground_truth") if g["fault_id"]}
    return used


def build_catalogue(src: Source) -> dict[str, list[Row]]:
    used = used_fault_ids(src)
    faults = [f for f in src.rows("svc.fault_codes") if f["fault_id"] in used]
    causes = [r for r in src.rows("svc.root_causes") if r["fault_id"] in used]
    cause_ids = {r["root_cause_id"] for r in causes}
    parts = [
        {"part_id": p["part_no"], "part_no": p["part_no"], "name": p["description"],
         "manufacturer": p["manufacturer"], "consumable": p["consumable"], "unit_cost": p["unit_cost_inr"]}
        for p in src.rows("svc.parts")
    ]
    fault_parts, seen = [], set()
    for fp in src.rows("svc.fault_parts"):
        if fp["fault_id"] not in used:
            continue
        key = (fp["fault_id"], fp["part_no"])
        if key not in seen:
            seen.add(key)
            fault_parts.append({"fault_id": fp["fault_id"], "part_id": fp["part_no"]})
    return {
        "svc.product_models": src.rows("svc.product_models"),
        "svc.service_bulletins": src.rows("svc.service_bulletins"),
        "svc.fault_codes": faults,
        "svc.parts": parts,
        "svc.part_model_compat": [_rename(r, {"part_no": "part_id"}) for r in src.rows("svc.part_model_compat")],
        "svc.root_causes": causes,
        "svc.root_cause_parts": [_rename(r, {"part_no": "part_id"}) for r in src.rows("svc.root_cause_parts")
                                 if r["root_cause_id"] in cause_ids],
        "svc.root_cause_procedures": [r for r in src.rows("svc.root_cause_procedures")
                                      if r["root_cause_id"] in cause_ids],
        "svc.fault_parts": fault_parts,
    }


def build_installed_base(src: Source) -> dict[str, list[Row]]:
    stock = [
        {"depot_id": s["depot_id"], "part_id": s["part_no"], "qty": s["on_hand"], "reserved": s["reserved"],
         "min_level": s["min_level"], "reorder_qty": s["reorder_qty"], "bin_location": s["bin_location"],
         "last_counted": s["last_counted"]}
        for s in src.rows("svc.stock_levels")
    ]
    return {
        "svc.depots": src.rows("svc.depots"),
        "svc.customers": src.rows("svc.customers"),
        "svc.customer_contacts": src.rows("svc.customer_contacts"),
        "svc.sites": [_rename(r, {"address_line": "address"}) for r in src.rows("svc.sites")],
        "svc.site_contacts": src.rows("svc.site_contacts"),
        "svc.site_depot_distances": src.rows("svc.site_depot_distances"),
        "svc.assets": src.rows("svc.assets"),
        "svc.contracts": src.rows("svc.service_contracts"),
        "svc.asset_bulletin_status": src.rows("svc.asset_bulletin_status"),
        "svc.stock": stock,
    }


def build_engineers(src: Source, cfg: SeedConfig) -> dict[str, list[Row]]:
    models = {m["model_id"]: m for m in src.rows("svc.product_models")}
    certs = src.rows("svc.certifications")
    family_cert = {c["product_family"]: c["cert_code"] for c in certs if c["product_family"]}
    held = {(ec["engineer_id"], ec["cert_code"]): ec for ec in src.rows("svc.engineer_certifications")}

    skills = []
    for s in src.rows("svc.engineer_skills"):
        cert_code = family_cert.get(models[s["model_id"]]["family"])
        ec = held.get((s["engineer_id"], cert_code))
        skills.append({**s, "cert_code": cert_code, "cert_expires_on": ec["expires_on"] if ec else None})

    engineers = src.rows("svc.engineers")
    contacts = {c["contact_id"]: c for c in src.rows("svc.customer_contacts")}
    eng_by_id = {e["engineer_id"]: e for e in engineers}
    users = []
    for u in [x for x in src.rows("app.users") if x["role"] != "admin"] + list(cfg.raw["demo_users"].get("extra", [])):  # no admin role (D-111)
        phone = None
        if u.get("engineer_id"):
            phone = eng_by_id[u["engineer_id"]]["phone"]
        elif u.get("contact_id"):
            phone = contacts[u["contact_id"]]["phone"]
        users.append({
            "user_id": u["user_id"], "email": u["email"], "display_name": u["display_name"], "role": u["role"],
            "phone": phone, "engineer_id": u.get("engineer_id"), "contact_id": u.get("contact_id"),
            "customer_id": u.get("customer_id"), "active": u.get("active", True),
        })
    # app.users.role has a foreign key to app.roles, which 0001 leaves empty. The three roles come from the
    # shared Phase 0 fixture fixtures/roles.json (permissions stay with the auth module).
    roles_file = cfg.root / cfg.raw["demo_users"]["roles_fixture"]
    roles = [{"role": r["role"], "description": r.get("description")}
             for r in json.loads(roles_file.read_text(encoding="utf-8"))]
    return {
        "app.roles": roles,
        "svc.certifications": certs,
        "svc.engineers": engineers,
        "svc.engineer_skills": skills,
        "svc.engineer_certifications": src.rows("svc.engineer_certifications"),
        "svc.engineer_availability": src.rows("svc.engineer_availability"),
        "app.users": users,
    }


def build_work_orders_history(src: Source) -> dict[str, list[Row]]:
    parts, refs, visits = defaultdict(list), defaultdict(list), defaultdict(list)
    for p in src.rows("svc.work_order_parts"):
        parts[p["wo_id"]].append({"line_no": p["line_no"], "part_id": p["part_no"], "qty": p["qty"],
                                  "unit_cost_inr": p["unit_cost_inr"], "line_total_inr": p["line_total_inr"]})
    for r in src.rows("svc.work_order_references"):
        refs[r["wo_id"]].append({"seq": r["seq"], "doc_id": r["doc_id"], "section_ref": r["section_ref"]})
    for v in src.rows("svc.visit_logs"):
        visits[v["wo_id"]].append({k: v[k] for k in v if k != "wo_id"})
    rows = []
    for wo in src.rows("svc.work_orders"):
        if not wo["is_historical"]:
            continue
        row = _rename(wo, {}, drop=("is_historical",))
        row["parts_used"] = sorted(parts[wo["wo_id"]], key=lambda x: x["line_no"])
        row["doc_refs"] = sorted(refs[wo["wo_id"]], key=lambda x: x["seq"])
        row["visit_logs"] = visits[wo["wo_id"]]
        rows.append(row)
    return {"svc.work_orders_history": rows}


def build_labelled_tickets(src: Source, cfg: SeedConfig) -> tuple[dict[str, list[Row]], list[Row], list[Row]]:
    """Returns (fixture tables, ground truth rows, attachment files to copy)."""
    new = [t for t in src.rows("svc.tickets") if not t["is_historical"]]
    new_ids = {t["ticket_id"] for t in new}
    split = {t["ticket_id"]: t["split"] for t in new}
    tickets = [_rename(t, {}, drop=("is_historical", "split")) for t in new]
    events = [_rename(e, {"event_type": "type"}) for e in src.rows("svc.ticket_events") if e["ticket_id"] in new_ids]

    up = cfg.raw["uploads"]
    attachments = [a for a in src.rows("svc.ticket_attachments") if a["ticket_id"] in new_ids]
    uploads = [
        {"upload_id": a["attachment_id"], "ticket_id": a["ticket_id"], "kind": up["kind"],
         "blob_path": f"{up['blob_prefix']}/{a['ticket_id']}/{a['filename']}", "filename": a["filename"],
         "mime_type": a["mime_type"], "sha256": a["sha256"]}
        for a in attachments
    ]
    photo_labels = {a["ticket_id"]: a for a in attachments}
    truth = []
    for gt in src.rows("eval.ticket_ground_truth"):
        row = dict(gt)
        row["split"] = row.get("split") or split.get(gt["ticket_id"])
        label = photo_labels.get(gt["ticket_id"])
        row["photo_upload_id"] = label["attachment_id"] if label else None
        row["photo_shows_code"] = label["shows_code"] if label else None
        row["photo_caption"] = label["caption"] if label else None
        truth.append(row)
    tables = {"svc.tickets": tickets, "svc.ticket_events": events, "app.uploads": uploads}
    return tables, truth, attachments


# ----------------------------------------------------------------------------------------- repo fit

# Contact columns that must hold placeholders only (repo rule: `example.invalid` and `PLACEHOLDER-*`).
_CONTACT_TABLES = ("svc.engineers", "svc.customer_contacts", "svc.site_contacts", "app.users")


def _placeholder_email(value: str | None) -> str | None:
    if not value or value.endswith("@example.invalid"):
        return value
    local, _, domain = value.partition("@")  # keep the company in the local part so emails stay unique
    return f"{local}.{domain.removesuffix('.example').split('.')[0]}@example.invalid"


def _placeholder_phone(value: str | None) -> str | None:
    if not value or value.startswith("PLACEHOLDER-"):
        return value
    return "PLACEHOLDER-" + value.lstrip("+")


def placeholder_contacts(by_step: dict[str, dict[str, list[Row]]]) -> None:
    """Rewrite every email and phone to a placeholder, in place. Running it twice changes nothing."""
    for tables in by_step.values():
        for table in _CONTACT_TABLES:
            for row in tables.get(table, []):
                if "email" in row:
                    row["email"] = _placeholder_email(row["email"])
                if "phone" in row:
                    row["phone"] = _placeholder_phone(row["phone"])
        for row in tables.get("svc.customers", []):
            if row.get("email_domain") and not row["email_domain"].endswith(".invalid"):
                row["email_domain"] = row["email_domain"] + ".invalid"


def phase0_columns(cfg: SeedConfig, by_step: dict[str, dict[str, list[Row]]]) -> None:
    """Add the columns the Phase 0 migration (0001) needs, in place, keeping the dataset's own columns.

    0001 has svc.engineer_availability(availability_id, starts_at, ends_at), app.users.name,
    svc.tickets.summary and svc.work_orders_history(history_id, fix, hours). The dataset names them
    differently. A day with no shift (off, leave, training) becomes a zero-length slot: no availability.
    """
    tz = cfg.raw["source"]["timezone_offset"]
    for tables in by_step.values():
        for r in tables.get("svc.engineer_availability", []):
            start, end = r.get("shift_start") or "00:00", r.get("shift_end") or "00:00"
            r["availability_id"] = f"AV-{r['engineer_id']}-{r['work_date']}"
            r["starts_at"] = f"{r['work_date']}T{start}:00{tz}"
            r["ends_at"] = f"{r['work_date']}T{end}:00{tz}"
        for r in tables.get("app.users", []):
            r["name"] = r.get("display_name")
        for r in tables.get("svc.tickets", []):
            r["summary"] = r.get("subject")
            r["status"] = r["status"].lower()  # the state rules (spec/states.yaml) use lower case
        for r in tables.get("svc.work_orders_history", []):
            r["history_id"] = r["wo_id"]
            r["fix"] = r.get("corrective_action")
            r["hours"] = r.get("labour_hours")


# ----------------------------------------------------------------------------------------- writing


def _dump(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def _meta(cfg: SeedConfig, src: Source, task: str, tables: dict[str, list[Row]]) -> dict[str, Any]:
    return {
        "contract": cfg.raw["fixtures"]["contract"],
        "version": cfg.raw["fixtures"]["version"],
        "task": task,
        "source": cfg.raw["source"]["name"],
        "source_sha256": src.fingerprint(),
        "generator_seed": cfg.raw["source"]["generator_seed"],
        "counts": {t: len(rows) for t, rows in tables.items()},
    }


def build(cfg: SeedConfig, source_dir: Path) -> dict[str, int]:
    src = Source(source_dir)
    by_step: dict[str, dict[str, list[Row]]] = {
        "catalogue": build_catalogue(src),
        "installed_base": build_installed_base(src),
        "engineers_users": build_engineers(src, cfg),
        "work_orders_history": build_work_orders_history(src),
    }
    tickets, truth, attachments = build_labelled_tickets(src, cfg)
    by_step["labelled_tickets"] = tickets
    placeholder_contacts(by_step)
    phase0_columns(cfg, by_step)
    photos = {}
    for a in attachments:  # check every photo before writing anything
        data = (source_dir / a["blob_path"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != a["sha256"]:
            raise ValueError(f"{a['blob_path']}: file does not match its sha256 in ticket_attachments.csv. "
                             "Use a consistent copy of the dataset (the zip).")
        photos[(a["ticket_id"], a["filename"])] = data

    counts: dict[str, int] = {}
    for step in cfg.steps:
        tables = by_step[step.name]
        if set(tables) != set(step.order):
            raise ValueError(f"step {step.name}: builder tables {sorted(tables)} != seed.toml order {sorted(step.order)}")
        ordered = {t: tables[t] for t in step.order}
        _dump(cfg.fixtures_dir / step.file, {"_meta": _meta(cfg, src, step.task, ordered), **ordered})
        counts.update({t: len(r) for t, r in ordered.items()})

    if "labelled_tickets" not in {s.name for s in cfg.steps}:
        return counts  # eval labels and photos come with task 156

    _dump(cfg.eval_dir / "ticket_ground_truth.json",
          {"_meta": {**_meta(cfg, src, "156", {"eval.ticket_ground_truth": truth}),
                     "note": "Held out. Never load into a schema the agent role can read."},
           "eval.ticket_ground_truth": truth})

    if cfg.attachments_dir.exists():
        shutil.rmtree(cfg.attachments_dir)
    for a in attachments:
        target = cfg.attachments_dir / a["ticket_id"] / a["filename"]
        data = (source_dir / a["blob_path"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != a["sha256"]:
            raise ValueError(f"{a['blob_path']}: file does not match its sha256 in ticket_attachments.csv. "
                             "Use a consistent copy of the dataset (the zip).")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return counts


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", help="dataset folder (default: env var named in seed.toml [source].dir_env)")
    args = parser.parse_args(argv)
    cfg = load_config()
    counts = build(cfg, cfg.source_dir(args.source))
    width = max(map(len, counts))
    for table, n in counts.items():
        print(f"{table:<{width}}  {n:>6}")
    print(f"fixtures written to {cfg.fixtures_dir}")


if __name__ == "__main__":
    main()
