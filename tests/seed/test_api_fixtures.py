"""The shared API fixtures (fixtures/*.json) hold the Phase 0 starter set plus the seed data, in sync."""

from __future__ import annotations

import json
import shutil

from scripts.seed.api_fixtures import TARGETS, grow


def test_api_fixtures_are_in_sync_with_the_seed_data(cfg, tmp_path):
    api = cfg.root / "fixtures"
    for name in TARGETS:
        shutil.copy2(api / f"{name}.json", tmp_path / f"{name}.json")
    written = grow(cfg, tmp_path)
    for name in written:
        assert (tmp_path / f"{name}.json").read_bytes() == (api / f"{name}.json").read_bytes(), (
            f"fixtures/{name}.json is out of date: run python -m scripts.seed.api_fixtures")


def test_starter_records_stay_first(cfg):
    steps = {s.name for s in cfg.steps}
    for name, (step, key, _) in TARGETS.items():
        if step not in steps:
            continue
        records = json.loads((cfg.root / "fixtures" / f"{name}.json").read_text(encoding="utf-8"))
        ids = [r[key] for r in records]
        assert len(ids) == len(set(ids)), f"{name}: duplicate ids"
        seed_ids = {r[key] for r in TARGETS[name][2](cfg)}
        starter = [i for i in ids if i not in seed_ids]
        assert ids[: len(starter)] == starter, f"{name}: Phase 0 starter records must stay first"
