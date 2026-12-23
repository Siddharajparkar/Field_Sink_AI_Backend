"""Lint tests for every contract file (C1 to C5, C7, C9)."""
import copy
import json
import re
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate as validate_openapi

ROOT = Path(__file__).resolve().parents[2]
VERSION = (ROOT / "contracts" / "VERSION").read_text(encoding="utf-8").strip()
WRITE_METHODS = {"post", "put", "patch", "delete"}


def load_yaml(rel):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))


def load_kb_contract():
    """C2 is contracts/kb_chunks.md: text for people, one json block for the tests."""
    text = (ROOT / "contracts" / "kb_chunks.md").read_text(encoding="utf-8")
    assert f"**Version:** {VERSION}" in text
    block = re.search(r"```json\n(.*?)\n```", text, flags=re.DOTALL)
    return json.loads(block.group(1))


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def openapi():
    return load_yaml("contracts/openapi/fieldserve.v1.yaml")


# ---------- versions ----------
def test_versions_match_contract_version_file(openapi):
    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION)
    assert openapi["info"]["x-contract-version"] == VERSION
    assert load_kb_contract()["version"] == VERSION
    assert load_json("contracts/mcp/calculator-mcp.json")["version"] == VERSION
    assert load_json("contracts/mcp/sms-mcp.json")["version"] == VERSION
    assert load_json("contracts/mcp/knowledge-mcp.json")["version"] == VERSION
    for rel in ("spec/states.yaml", "config/registry.yaml", "contracts/jobs.yaml"):
        assert load_yaml(rel)["version"] == VERSION, rel


# ---------- C1 OpenAPI ----------
def test_openapi_is_valid(openapi):
    validate_openapi(openapi)


def test_every_operation_has_roles_and_writes_take_idempotency_key(openapi):
    for path, item in openapi["paths"].items():
        shared = item.get("parameters", [])
        for method, op in item.items():
            if method == "parameters":
                continue
            assert "x-roles" in op, f"{method} {path} has no x-roles"
            if method in WRITE_METHODS:
                refs = [p.get("$ref") for p in shared + op.get("parameters", [])]
                assert "#/components/parameters/IdempotencyKey" in refs, f"{method} {path}"


def test_list_endpoints_are_paged(openapi):
    for path, item in openapi["paths"].items():
        get = item.get("get")
        if not get:
            continue
        ok = get["responses"].get("200", {}).get("content", {}).get("application/json", {})
        ref = ok.get("schema", {}).get("$ref", "")
        if ref.endswith("Page"):
            refs = [p.get("$ref") for p in get.get("parameters", [])]
            assert "#/components/parameters/Limit" in refs, path
            assert "#/components/parameters/Cursor" in refs, path


def test_plan_endpoint_groups_present(openapi):
    needed = [
        "/auth/login", "/auth/refresh", "/auth/logout", "/me", "/auth/dev-login", "/config/runtime", "/admin/config/{key}",
        "/chat/threads", "/chat/threads/{id}", "/chat/threads/{id}/messages",
        "/chat/threads/{id}/stream", "/customer/tickets", "/tickets", "/tickets/{id}",
        "/tickets/{id}/timeline", "/tickets/{id}/feedback", "/approvals",
        "/approvals/{id}/decide", "/engineer/jobs", "/engineer/jobs/{id}/visit-pack",
        "/engineer/offers/{id}/accept", "/engineer/offers/{id}/reject",
        "/engineer/jobs/{id}/start", "/copilot/sessions", "/copilot/sessions/{id}/messages",
        "/copilot/sessions/{id}/stream", "/jobs/{id}/notes", "/jobs/{id}/draft-log",
        "/jobs/{id}/confirm-log", "/jobs/{id}/request-review", "/jobs/{id}/review",
        "/jobs/{id}/fix-failed", "/uploads", "/uploads/{id}", "/uploads/{id}/link",
        "/lead/board", "/lead/exceptions", "/audit", "/audit/{id}/undo", "/learning/report",
        "/admin/users", "/admin/certifications", "/admin/contacts", "/kb/documents",
        "/kb/uploads", "/kb/ingestion-runs", "/kb/sections/{chunk_id}", "/kb/retrieval-logs", "/notifications",
        "/notifications/stream", "/sync/batch", "/health",
    ]
    missing = [p for p in needed if p not in openapi["paths"]]
    assert not missing, missing


# ---------- C7 fixtures validate against C1 schemas ----------
FIXTURE_SCHEMAS = {
    "product_models": "ProductModel",
    "fault_codes": "FaultCode",
    "customers": "Customer",
    "assets": "Asset",
    "contacts": "Contact",
    "engineers": "Engineer",
    "tickets": "Ticket",
    "work_orders": "WorkOrder",
    "kb_chunks": "KbChunk",
    "resolved_cases": "ResolvedCase",
    "users": "Me",
}
FIXTURE_COUNTS = {
    "product_models": 2, "fault_codes": 10, "customers": 3, "assets": 6, "contacts": 3,
    "engineers": 3, "tickets": 3, "work_orders": 1, "kb_chunks": 3, "resolved_cases": 2, "users": 5,
}


def _to_jsonschema(node):
    """OpenAPI 3.0 'nullable' is not JSON Schema. Convert it."""
    node = copy.deepcopy(node)

    def walk(n):
        if isinstance(n, dict):
            if n.pop("nullable", False) and isinstance(n.get("type"), str):
                n["type"] = [n["type"], "null"]
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)

    walk(node)
    return node


@pytest.mark.parametrize("name,schema", FIXTURE_SCHEMAS.items())
def test_fixtures_match_openapi_schemas(openapi, name, schema):
    items = load_json(f"fixtures/{name}.json")
    assert len(items) >= FIXTURE_COUNTS[name]  # M5 grows the fixtures from Day 1, so these are minimums
    components = _to_jsonschema(openapi["components"])
    validator = Draft202012Validator({"$ref": f"#/components/schemas/{schema}", "components": components})
    for item in items:
        errors = list(validator.iter_errors(item))
        assert not errors, f"{name}: {errors[0].message}"


def test_fixture_contacts_are_placeholders_only():
    for name in ("contacts", "engineers", "users"):
        for item in load_json(f"fixtures/{name}.json"):
            assert item["x-placeholder"] is True
            assert item["email"].endswith("@example.invalid")
            assert item["phone"].startswith("PLACEHOLDER-")


def test_fixture_statuses_exist_in_state_spec():
    states = {s["name"] for s in load_yaml("spec/states.yaml")["states"]}
    for ticket in load_json("fixtures/tickets.json"):
        assert ticket["status"] in states


# ---------- C2 index schema ----------
def test_index_schema():
    schema = load_kb_contract()
    assert schema["storage"] == {
        "engine": "PostgreSQL",
        "extension": "vector",
        "minimum_version": 16,
    }
    assert schema["table"] == "kb.chunks"
    assert schema["columns"]["embedding"]["type"] == "vector(1536)"
    assert schema["columns"]["tsv"]["type"] == "tsvector"
    assert schema["columns"]["tsv"]["generated_from"] == "chunk_text"
    assert {index["method"] for index in schema["indexes"]} == {"hnsw", "gin"}
    assert set(schema["doc_types"]) == {"manual", "sop", "bulletin", "resolved_case", "lesson", "image_case"}
    for field in ("acl_role", "product_id", "content_hash", "section_ref", "chunk_text", "embedding", "tsv"):
        assert field in schema["columns"]
    assert set(schema["ingestion_required_fields"]) <= set(schema["columns"])
    pattern = re.compile(schema["chunk_id"]["pattern"])
    assert pattern.match(schema["chunk_id"]["example"])
    for chunk in load_json("fixtures/kb_chunks.json"):
        assert pattern.match(chunk["chunk_id"])
        assert chunk["doc_type"] in schema["doc_types"]
        assert chunk["chunk_id"].startswith(f"{chunk['doc_id']}:{chunk['section_ref']}:")


# ---------- C3 MCP ----------
@pytest.mark.parametrize("rel", ["contracts/mcp/sms-mcp.json", "contracts/mcp/knowledge-mcp.json",
                                 "contracts/mcp/calculator-mcp.json"])
def test_mcp_tool_schemas(rel):
    data = load_json(rel)
    names = [t["name"] for t in data["tools"]]
    assert len(names) == len(set(names)) and names
    for tool in data["tools"]:
        Draft202012Validator.check_schema(tool["input_schema"])
        Draft202012Validator.check_schema(tool["output_schema"])


def test_knowledge_mcp_tool_names_match_plan():
    names = {t["name"] for t in load_json("contracts/mcp/knowledge-mcp.json")["tools"]}
    assert names == {"search_documents", "get_section", "similar_work_orders", "propose_kb_entry"}


# ---------- C4 states ----------
def test_states_spec():
    spec = load_yaml("spec/states.yaml")
    names = [s["name"] for s in spec["states"]]
    assert len(names) == 12 and len(set(names)) == 12
    assert spec["initial"] in names
    assert set(spec["terminal"]) <= set(names)
    out = {n: [] for n in names}
    for t in spec["transitions"]:
        assert t["from"] in names and t["to"] in names and t["by"]
        out[t["from"]].append(t["to"])
    for n in names:
        if n in spec["terminal"]:
            assert not out[n], f"terminal state {n} has exits"
        else:
            assert out[n], f"dead end: {n}"
    seen, todo = set(), [spec["initial"]]
    while todo:
        cur = todo.pop()
        if cur not in seen:
            seen.add(cur)
            todo += out[cur]
    assert seen == set(names), f"unreachable: {set(names) - seen}"


# ---------- C5 config registry ----------
TYPES = {"number": (int, float), "integer": (int,), "string": (str,), "boolean": (bool,),
         "object": (dict,), "array": (list,)}
ALLOWED_FIELDS = {"developer_only", "type", "unit", "min", "max", "default", "owner", "todo", "note"}


def test_config_registry():
    keys = load_yaml("config/registry.yaml")["keys"]
    assert keys
    for name, spec in keys.items():
        assert set(spec) <= ALLOWED_FIELDS, f"{name}: unknown fields {set(spec) - ALLOWED_FIELDS}"
        assert spec["type"] in TYPES, name
        assert spec["owner"] in {"M1", "M2", "M3", "M4", "M5"}, name
        assert "default" in spec, name
        default = spec["default"]
        if default is None:
            assert spec.get("todo") == "TODO-M1", f"{name}: no default and not marked TODO-M1"
            continue
        assert isinstance(default, TYPES[spec["type"]]), name
        if spec["type"] in ("number", "integer"):
            if spec.get("min") is not None:
                assert default >= spec["min"], name
            if spec.get("max") is not None:
                assert default <= spec["max"], name


def test_config_registry_covers_plan_values():
    keys = set(load_yaml("config/registry.yaml")["keys"])
    wanted = ["approval.cost_threshold", "review.deadline_hours", "estimate.max_retries",
              "retention.months", "retry.max_attempts", "budget.per_ticket",
              "learning.duplicate_similarity_threshold", "languages.supported",
              "sla.response_hours_by_priority", "approval.timer_minutes_by_priority"]
    assert set(wanted) <= keys


# ---------- C9 jobs ----------
def test_jobs_contract():
    jobs = load_yaml("contracts/jobs.yaml")
    assert {"triage_ticket", "settle_work_order", "learn_case", "reflect_failure", "retention", "review_deadline", "ingest_run"} <= set(jobs["jobs"])
    for job in jobs["jobs"].values():
        Draft202012Validator.check_schema(job["payload"])
    hook = jobs["webhooks"]["ticket.created"]
    assert hook["signature"]["algorithm"] == "HMAC-SHA256"
    Draft202012Validator.check_schema(hook["payload"])
