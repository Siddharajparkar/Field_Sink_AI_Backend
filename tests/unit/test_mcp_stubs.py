"""Each MCP stub answers calls that match contracts/mcp/*.json."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from mcp.server.mcpserver.exceptions import UnexpectedToolError

from app.core import deps
from app.core.settings import Settings
from app.db.rls import RlsContext
from app.main import create_app
from app.modules.mcp.acting_as import acting_as
from app.modules.mcp.registry import SERVERS, build_server
from tests.support import ROOT

CONTRACTS = {
    "sms": "sms-mcp",
    "knowledge": "knowledge-mcp",
    "calculator": "calculator-mcp",
}

SAMPLE_ARGS = {
    # SMS MCP
    "get_asset": {
        "asset_id": "a-1",
    },
    "get_contract": {
        "asset_id": "a-1",
    },
    "check_stock": {
        "part_id": "p-1",
    },
    "get_ticket": {
        "ticket_id": "t-1",
    },
    "create_ticket": {
        "customer_id": "c-1",
        "asset_id": "a-1",
        "summary": "x",
        "idempotency_key": "test-create-ticket-1",
    },
    "get_work_order": {
        "wo_id": "wo-1",
    },
    "create_work_order": {
        "ticket_id": "t-1",
        "est_cost": 10.0,
        "idempotency_key": "test-create-wo-1",
    },
    "update_work_order_status": {
        "wo_id": "wo-1",
        "status": "in_progress",
        "idempotency_key": "test-update-wo-1",
    },
    # Knowledge MCP
    "search_documents": {
        "query": "condenser coil",
    },
    "get_section": {
        "chunk_id": "man-x100:4.2:0",
    },
    "similar_work_orders": {
        "fault_id": "f-02",
    },
    "propose_kb_entry": {
        "title": "t",
        "body": "b",
        "ticket_id": "t-1",
    },
    # Calculator MCP
    "sum": {
        "numbers": [1.5, 2.5, 3],
    },
    "multiply": {
        "a": 2.5,
        "b": 4,
    },
    "divide": {
        "a": 9,
        "b": 4,
        "places": 2,
    },
    "percent": {
        "value": 1200,
        "percent": 18,
    },
    "hours_to_sla": {
        "opened_at": "2026-12-10T08:00:00Z",
        "sla_hours": 4,
        "now": "2026-12-10T09:30:00Z",
    },
}


def contract(name):
    return json.loads(
        (ROOT / "contracts" / "mcp" / f"{CONTRACTS[name]}.json").read_text(encoding="utf-8")
    )


def call(server, tool, args):
    result = asyncio.run(server.call_tool(tool, args))
    assert not result.is_error
    return json.loads(result.content[0].text)


@pytest.mark.parametrize("name", CONTRACTS)
def test_tool_names_and_inputs_match_the_contract(name):
    tools = {t.name: t for t in asyncio.run(build_server(name).list_tools())}
    spec = {t["name"]: t for t in contract(name)["tools"]}
    assert set(tools) == set(spec)
    for tool_name, wanted in spec.items():
        schema = tools[tool_name].input_schema
        assert set(schema["properties"]) == set(wanted["input_schema"].get("properties", {})), (
            tool_name
        )
        assert set(schema.get("required", [])) == set(wanted["input_schema"].get("required", [])), (
            tool_name
        )


@pytest.mark.parametrize("name", CONTRACTS)
def test_one_call_per_tool_matches_the_output_schema(name):
    deps.reset_deps()
    deps.get_config_service().set("approval.cost_threshold", 1000, actor="test")
    server = build_server(name)
    # sms writes go through the Tool Gateway, which lets only the system and the lead create records
    with acting_as(RlsContext(role="system" if name == "sms" else "engineer")):
        for tool in contract(name)["tools"]:
            output = call(server, tool["name"], SAMPLE_ARGS[tool["name"]])
            errors = list(Draft202012Validator(tool["output_schema"]).iter_errors(output))
            assert not errors, f"{tool['name']}: {errors[0].message}"


def test_knowledge_search_finds_the_right_chunk_and_never_returns_candidates():
    server = build_server("knowledge")
    with acting_as(RlsContext(role="engineer")):
        assert (
            call(server, "search_documents", {"query": "condenser coil"})["hits"][0]["chunk_id"]
            == "man-x100:4.2:0"
        )
        cases = call(server, "similar_work_orders", {"fault_id": "f-06"})["cases"]
        assert cases == []  # the only case for f-06 is a candidate
        assert (
            call(server, "propose_kb_entry", SAMPLE_ARGS["propose_kb_entry"])["status"]
            == "candidate"
        )


def test_sms_work_order_threshold_rule():
    deps.reset_deps()
    config = deps.get_config_service()
    config.set("approval.cost_threshold", 100, actor="test")
    server = build_server("sms")
    args = {"ticket_id": "t-1", "est_cost": 500.0}
    with acting_as(RlsContext(role="system")):
        with pytest.raises(Exception, match="create_work_order"):
            asyncio.run(server.call_tool("create_work_order", args))
        ok = call(server, "create_work_order", {**args, "approval_ref": "ap-1"})
        assert ok["status"] == "new"
    deps.reset_deps()


def test_sms_writes_are_refused_without_the_right_to_write():
    server = build_server("sms")
    with pytest.raises(Exception, match="create_work_order"):
        asyncio.run(server.call_tool("create_work_order", {"ticket_id": "t-1", "est_cost": 1.0}))


def test_toolbox_answers():
    assert "now" in call(build_server("toolbox"), "get_server_time", {})


def test_servers_are_mounted_in_the_same_app_and_answer_over_http():
    app = create_app(settings=Settings(app_profile="dev"))
    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
    with TestClient(app) as client:
        for name in SERVERS:
            r = client.post(
                f"/mcp/{name}/mcp",
                headers=headers,
                json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            )
            assert r.status_code == 200, (name, r.status_code, r.text[:200])
            assert r.json()["result"]["tools"]


def test_mcp_stubs_are_not_mounted_in_production():
    from tests.support import register_real_adapters, unregister_real_adapters

    try:
        ports = register_real_adapters()
        app = create_app(
            settings=Settings(app_profile="production", adapters=ports, jwt_secret="j", database_url="postgresql://x")
        )
    finally:
        unregister_real_adapters()
    assert TestClient(app).post("/mcp/sms/mcp", json={}).status_code == 404


def test_calculator_tools_are_exact_and_have_no_side_effects():
    server = build_server("calculator")
    assert call(server, "sum", {"numbers": [0.5, 0.25, 4]})["result"] == 4.75
    assert call(server, "multiply", {"a": 2.5, "b": 1200})["result"] == 3000
    assert call(server, "percent", {"value": 1200, "percent": 18})["result"] == 216
    assert call(server, "sum", {"numbers": [0.1, 0.2]})["result"] == 0.3  # decimals, not floats
    assert call(server, "divide", {"a": 10, "b": 3, "places": 2})["result"] == 3.33
    assert call(server, "multiply", {"a": 2.675, "b": 1, "places": 2})["result"] == 2.68  # half up
    with pytest.raises(UnexpectedToolError):  # the Triage Calculator turns this into an error the model reads
        asyncio.run(server.call_tool("divide", {"a": 1, "b": 0}))
    late = call(
        server,
        "hours_to_sla",
        {"opened_at": "2026-12-10T08:00:00Z", "sla_hours": 4, "now": "2026-12-10T13:00:00Z"},
    )
    assert late["hours_left"] == -1  # one hour late
