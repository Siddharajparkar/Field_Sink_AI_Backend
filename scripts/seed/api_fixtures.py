"""Grow the shared API fixtures (fixtures/*.json, C7) from the seed data in fixtures/seed/.

    python -m scripts.seed.api_fixtures

Master plan Part 6.3: M5 grows the Phase 0 starter set; the same files drive the backend endpoint answers, the
frontend mock mode and the tests. Each record is cut to its C1 schema shape (tests/contract checks it).
The Phase 0 starter records stay first and unchanged, because endpoints and other fixtures refer to their ids.
Only files whose seed step is in seed.toml are written. Running it twice changes nothing.
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .config import SeedConfig, load_config

Row = dict[str, Any]


def _seed(cfg: SeedConfig, step: str) -> dict[str, list[Row]]:
    return json.loads((cfg.fixtures_dir / cfg.step(step).file).read_text(encoding="utf-8"))


def product_models(cfg: SeedConfig) -> list[Row]:
    return [{"model_id": m["model_id"], "name": m["name"], "family": m["family"]}
            for m in _seed(cfg, "catalogue")["svc.product_models"]]


def fault_codes(cfg: SeedConfig) -> list[Row]:
    cat = _seed(cfg, "catalogue")
    causes = defaultdict(list)
    for rc in cat["svc.root_causes"]:
        causes[rc["fault_id"]].append({"root_cause_id": rc["root_cause_id"], "description": rc["description"],
                                       "typical_fix": rc["typical_fix"], "typical_hours": rc["typical_hours"]})
    return [{"fault_id": f["fault_id"], "model_id": f["model_id"], "code": f["code"], "title": f["title"],
             "severity": f["severity"], "root_causes": causes[f["fault_id"]]}
            for f in cat["svc.fault_codes"]]


def customers(cfg: SeedConfig) -> list[Row]:
    base = _seed(cfg, "installed_base")
    sites = defaultdict(list)
    for s in base["svc.sites"]:
        sites[s["customer_id"]].append({"site_id": s["site_id"], "address": s["address"],
                                        "lat": s["lat"], "lon": s["lon"]})
    return [{"customer_id": c["customer_id"], "name": c["name"], "sites": sites[c["customer_id"]]}
            for c in base["svc.customers"]]


def assets(cfg: SeedConfig) -> list[Row]:
    keys = ("asset_id", "site_id", "model_id", "serial_no", "qr_code", "install_date")
    return [{k: a[k] for k in keys if a.get(k) is not None} for a in _seed(cfg, "installed_base")["svc.assets"]]


def contacts(cfg: SeedConfig) -> list[Row]:
    keys = ("contact_id", "customer_id", "name", "email", "phone", "is_signoff")
    return [{**{k: c[k] for k in keys}, "x-placeholder": True}
            for c in _seed(cfg, "installed_base")["svc.customer_contacts"]]


def engineers(cfg: SeedConfig) -> list[Row]:
    eng = _seed(cfg, "engineers_users")
    skills = defaultdict(list)
    for s in eng["svc.engineer_skills"]:
        skills[s["engineer_id"]].append(s["model_id"])
    return [{"engineer_id": e["engineer_id"], "depot_id": e["depot_id"], "name": e["name"], "email": e["email"],
             "phone": e["phone"], "skills": sorted(skills[e["engineer_id"]]), "x-placeholder": True}
            for e in eng["svc.engineers"]]


# API fixture file -> (seed step it comes from, id field, builder)
TARGETS: dict[str, tuple[str, str, Callable[[SeedConfig], list[Row]]]] = {
    "product_models": ("catalogue", "model_id", product_models),
    "fault_codes": ("catalogue", "fault_id", fault_codes),
    "customers": ("installed_base", "customer_id", customers),
    "assets": ("installed_base", "asset_id", assets),
    "contacts": ("installed_base", "contact_id", contacts),
    "engineers": ("engineers_users", "engineer_id", engineers),
}


def grow(cfg: SeedConfig, api_dir: Path | None = None) -> dict[str, tuple[int, int]]:
    """Returns {file: (starter records kept, seed records added)}."""
    api_dir = api_dir or cfg.root / "fixtures"
    steps = {s.name for s in cfg.steps}
    out = {}
    for name, (step, key, build) in TARGETS.items():
        if step not in steps:
            continue
        path = api_dir / f"{name}.json"
        current = json.loads(path.read_text(encoding="utf-8"))
        added = build(cfg)
        seed_ids = {r[key] for r in added}
        starter = [r for r in current if r[key] not in seed_ids]
        path.write_text(json.dumps(starter + added, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                        newline="\n")  # the same bytes on Windows and Linux
        out[name] = (len(starter), len(added))
    return out


def main() -> None:
    for name, (kept, added) in grow(load_config()).items():
        print(f"fixtures/{name}.json: {kept} Phase 0 starter records kept, {added} seed records added")


if __name__ == "__main__":
    main()
