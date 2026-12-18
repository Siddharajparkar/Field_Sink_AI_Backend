"""C7 fixture checks: counts from seed.toml, keys, links, and each task's 'done when' rule. No database needed."""

from __future__ import annotations

import hashlib
import re
from collections import Counter

import pytest

from .conftest import need, reference_primary_keys


def test_counts_match_config(cfg, fixtures):
    seeded = {t for s in cfg.steps for t in s.order}
    for table, expected in cfg.raw["expected_counts"].items():
        if table in seeded:  # counts of later tasks are checked once their step is in seed.toml
            assert len(fixtures[table]) == expected, table


def test_meta_counts_match_rows(cfg):
    import json

    for step in cfg.steps:
        data = json.loads((cfg.fixtures_dir / step.file).read_text(encoding="utf-8"))
        meta = data["_meta"]
        assert meta["contract"] == cfg.raw["fixtures"]["contract"]
        assert meta["version"] == cfg.raw["fixtures"]["version"]
        assert meta["task"] == step.task
        assert meta["counts"] == {t: len(data[t]) for t in step.order}


@pytest.mark.parametrize("table,pk", sorted(reference_primary_keys().items()))
def test_primary_keys_unique_and_filled(fixtures, table, pk):
    need(fixtures, table)
    keys = [tuple(r[c] for c in pk) for r in fixtures[table]]
    assert all(all(v is not None for v in k) for k in keys), table
    dupes = [k for k, n in Counter(keys).items() if n > 1]
    assert not dupes, f"{table}: duplicate keys {dupes[:5]}"


LINKS = [  # (child table, column, parent table, parent column) - foreign keys inside a schema
    ("svc.fault_codes", "model_id", "svc.product_models", "model_id"),
    ("svc.root_causes", "fault_id", "svc.fault_codes", "fault_id"),
    ("svc.root_cause_parts", "part_id", "svc.parts", "part_id"),
    ("svc.root_cause_parts", "root_cause_id", "svc.root_causes", "root_cause_id"),
    ("svc.root_cause_procedures", "root_cause_id", "svc.root_causes", "root_cause_id"),
    ("svc.fault_parts", "fault_id", "svc.fault_codes", "fault_id"),
    ("svc.fault_parts", "part_id", "svc.parts", "part_id"),
    ("svc.part_model_compat", "part_id", "svc.parts", "part_id"),
    ("svc.sites", "customer_id", "svc.customers", "customer_id"),
    ("svc.sites", "depot_id", "svc.depots", "depot_id"),
    ("svc.customer_contacts", "customer_id", "svc.customers", "customer_id"),
    ("svc.site_contacts", "site_id", "svc.sites", "site_id"),
    ("svc.assets", "site_id", "svc.sites", "site_id"),
    ("svc.assets", "model_id", "svc.product_models", "model_id"),
    ("svc.contracts", "asset_id", "svc.assets", "asset_id"),
    ("svc.asset_bulletin_status", "bulletin_id", "svc.service_bulletins", "bulletin_id"),
    ("svc.stock", "part_id", "svc.parts", "part_id"),
    ("svc.stock", "depot_id", "svc.depots", "depot_id"),
    ("svc.engineers", "depot_id", "svc.depots", "depot_id"),
    ("svc.engineer_skills", "engineer_id", "svc.engineers", "engineer_id"),
    ("svc.engineer_skills", "model_id", "svc.product_models", "model_id"),
    ("svc.engineer_certifications", "cert_code", "svc.certifications", "cert_code"),
    ("svc.engineer_availability", "engineer_id", "svc.engineers", "engineer_id"),
    ("svc.tickets", "asset_id", "svc.assets", "asset_id"),
    ("svc.tickets", "reported_by_contact_id", "svc.customer_contacts", "contact_id"),
    ("svc.ticket_events", "ticket_id", "svc.tickets", "ticket_id"),
    # cross-schema and history links: plain ids, checked here instead of by a foreign key
    ("app.users", "engineer_id", "svc.engineers", "engineer_id"),
    ("app.users", "contact_id", "svc.customer_contacts", "contact_id"),
    ("app.uploads", "ticket_id", "svc.tickets", "ticket_id"),
    ("svc.work_orders_history", "asset_id", "svc.assets", "asset_id"),
    ("svc.work_orders_history", "fault_id", "svc.fault_codes", "fault_id"),
    ("svc.work_orders_history", "root_cause_id", "svc.root_causes", "root_cause_id"),
    ("svc.work_orders_history", "engineer_id", "svc.engineers", "engineer_id"),
    ("svc.asset_bulletin_status", "completed_wo_id", "svc.work_orders_history", "wo_id"),
]


@pytest.mark.parametrize("child,col,parent,pcol", LINKS, ids=[f"{c}.{k}" for c, k, _, _ in LINKS])
def test_links_resolve(fixtures, child, col, parent, pcol):
    need(fixtures, child, parent)
    known = {r[pcol] for r in fixtures[parent]}
    broken = {r[col] for r in fixtures[child] if r.get(col) is not None and r[col] not in known}
    assert not broken, f"{child}.{col} -> {parent}: {sorted(broken)[:5]}"


# ---- 151 catalogue
def test_151_catalogue(cfg, fixtures):
    need(fixtures, "svc.root_causes")
    faults_with_causes = {r["fault_id"] for r in fixtures["svc.root_causes"]}
    assert len(faults_with_causes) == cfg.raw["expected_scenarios"]["fault_codes_with_root_causes"]
    flagged = {f["fault_id"] for f in fixtures["svc.fault_codes"] if f["has_root_cause_catalogue"]}
    assert flagged == faults_with_causes
    for rc in fixtures["svc.root_causes"]:
        assert rc["typical_fix"] and rc["typical_hours"] > 0, rc["root_cause_id"]
    assert all(p["unit_cost"] >= 0 for p in fixtures["svc.parts"])
    models_with_faults = {f["model_id"] for f in fixtures["svc.fault_codes"]}
    assert models_with_faults == {m["model_id"] for m in fixtures["svc.product_models"]}


def test_151_only_fault_codes_the_seed_uses(fixtures, ground_truth):
    """The catalogue keeps exactly the fault codes of the 300 historical work orders and the 60 new tickets."""
    need(fixtures, "svc.work_orders_history", "svc.tickets")
    used = {w["fault_id"] for w in fixtures["svc.work_orders_history"] if w["fault_id"]}
    used |= {g["fault_id"] for g in ground_truth if g["fault_id"]}
    assert {f["fault_id"] for f in fixtures["svc.fault_codes"]} == used
    causes = {r["root_cause_id"]: r["fault_id"] for r in fixtures["svc.root_causes"]}
    for g in ground_truth:
        for rc in filter(None, [g["root_cause_id"], *(g["alternative_root_cause_ids"] or "").split(";")]):
            assert causes.get(rc) == g["fault_id"], (g["ticket_id"], rc)


# ---- 152 installed base
def test_152_installed_base(fixtures):
    need(fixtures, "svc.contracts", "svc.stock")
    assert {c["asset_id"] for c in fixtures["svc.contracts"]} == {a["asset_id"] for a in fixtures["svc.assets"]}
    assert all(c["response_hours"] > 0 for c in fixtures["svc.contracts"])
    depots, parts = fixtures["svc.depots"], fixtures["svc.parts"]
    assert {(s["depot_id"], s["part_id"]) for s in fixtures["svc.stock"]} == {
        (d["depot_id"], p["part_id"]) for d in depots for p in parts}
    assert all(0 <= s["reserved"] <= s["qty"] for s in fixtures["svc.stock"])
    assert {a["site_id"] for a in fixtures["svc.assets"]} == {s["site_id"] for s in fixtures["svc.sites"]}


# ---- 153 engineers and demo users
def test_153_uncertified_engineers(cfg, fixtures):
    need(fixtures, "svc.engineer_skills")
    uncertified = {s["engineer_id"] for s in fixtures["svc.engineer_skills"] if s["cert_expires_on"] is None}
    uncertified |= {c["engineer_id"] for c in fixtures["svc.engineer_certifications"] if c["status"] == "expired"}
    assert len(uncertified) >= cfg.raw["expected_scenarios"]["min_uncertified_engineers"]


def test_153_demo_users(cfg, fixtures):
    need(fixtures, "app.users")
    users = fixtures["app.users"]
    assert {u["role"] for u in users} == set(cfg.raw["expected_scenarios"]["demo_roles"])
    assert len({u["email"].lower() for u in users}) == len(users)
    for u in users:
        assert "password_hash" not in u, "passwords are set at seed time, never stored in fixtures"
        if u["role"] == "customer":
            assert u["phone"] and u["email"] and u["contact_id"] and u["customer_id"], u["user_id"]
        if u["role"] == "engineer":
            assert u["engineer_id"], u["user_id"]
    engineer_users = {u["engineer_id"] for u in users if u["role"] == "engineer"}
    assert engineer_users == {e["engineer_id"] for e in fixtures["svc.engineers"]}


# ---- 154 work orders
def test_154_work_orders_have_fault_cause_parts_hours(cfg, fixtures):
    need(fixtures, "svc.work_orders_history")
    wos = fixtures["svc.work_orders_history"]
    corrective = [w for w in wos if w["wo_type"] == "CORRECTIVE"]
    assert len(corrective) == cfg.raw["expected_scenarios"]["corrective_work_orders"]
    causes = {r["root_cause_id"]: r for r in fixtures["svc.root_causes"]}
    for w in corrective:
        assert w["fault_id"] and w["root_cause_id"] and w["labour_hours"] > 0, w["wo_id"]
        assert causes[w["root_cause_id"]]["fault_id"] == w["fault_id"], w["wo_id"]
    for w in wos:
        assert isinstance(w["parts_used"], list) and w["labour_hours"] is not None, w["wo_id"]
        assert round(sum(p["line_total_inr"] for p in w["parts_used"]), 2) == round(w["parts_cost_inr"] or 0, 2)


# ---- 156 labelled tickets
def test_156_tickets_are_unlabelled_inputs(fixtures):
    need(fixtures, "svc.tickets")
    for t in fixtures["svc.tickets"]:
        assert t["status"] == "new" and t["fault_id"] is None and t["priority"] is None, t["ticket_id"]
        assert "split" not in t and "is_historical" not in t
    for u in fixtures["app.uploads"]:
        assert not {"caption", "shows_code", "extracted_code"} & set(u), "photo labels belong in fixtures/eval"


def test_156_ground_truth(cfg, fixtures, ground_truth):
    need(fixtures, "svc.tickets")
    sc = cfg.raw["expected_scenarios"]
    assert {g["ticket_id"] for g in ground_truth} == {t["ticket_id"] for t in fixtures["svc.tickets"]}
    assert sum(bool(g["above_cost_threshold"]) for g in ground_truth) == sc["tickets_above_cost_threshold"]
    assert sum(g["split"] == "test" for g in ground_truth) == sc["test_split_tickets"]
    photo = [g for g in ground_truth if g["photo_upload_id"]]
    assert len(photo) == len(fixtures["app.uploads"])
    assert all(g["photo_shows_code"] for g in photo)


def test_156_photos_present_and_hashed(cfg, fixtures):
    need(fixtures, "app.uploads")
    for u in fixtures["app.uploads"]:
        path = cfg.attachments_dir / u["ticket_id"] / u["filename"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == u["sha256"], path


def _sentences(text: str, min_chars: int) -> set[str]:
    parts = re.split(r"(?<=[.!?])\s+", " ".join(text.lower().split()))
    return {p.rstrip(".!?") for p in parts if len(p.rstrip(".!?")) >= min_chars}


def test_156_no_ticket_text_copied_from_work_orders(cfg, fixtures):
    """A ticket sentence may not appear in a historical work order. Phrases that come from the manual's own
    fault table (title, symptom, probable cause) are shared vocabulary, not copied work-order text."""
    need(fixtures, "svc.tickets", "svc.work_orders_history")
    min_chars = cfg.raw["expected_scenarios"]["copied_text_min_chars"]
    norm = lambda s: " ".join((s or "").lower().split())
    fields = ("reported_problem", "diagnosis", "corrective_action", "verification", "engineer_notes_raw")
    wo_text = " ".join(norm(w[f]) for w in fixtures["svc.work_orders_history"] for f in fields)
    manual_text = " ".join(norm(f[k]) for f in fixtures["svc.fault_codes"] for k in ("title", "symptom", "probable_cause"))
    for t in fixtures["svc.tickets"]:
        for s in _sentences(f"{t['subject']}. {t['description']}", min_chars):
            assert s not in wo_text or s in manual_text, f"{t['ticket_id']} copies work-order text: {s!r}"


def test_contacts_are_placeholders_only(fixtures):
    """Repo rule: no real phone or email in the repo (`example.invalid` and `PLACEHOLDER-*` only)."""
    for table in ("svc.engineers", "svc.customer_contacts", "svc.site_contacts", "app.users"):
        for row in fixtures.get(table, []):
            assert row.get("email") is None or row["email"].endswith("@example.invalid"), (table, row["email"])
            assert row.get("phone") is None or row["phone"].startswith("PLACEHOLDER-"), (table, row["phone"])
