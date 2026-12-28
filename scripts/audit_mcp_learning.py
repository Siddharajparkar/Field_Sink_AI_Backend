"""Live audit of the MCP servers and the self-learning loop against a RUNNING backend (Python only, no secrets printed).

    uv run python -m scripts.audit_mcp_learning                 read-only checks
    uv run python -m scripts.audit_mcp_learning --approve       also approves ONE learned fix that waits for the lead

Settings (environment, names only):
  API_URL          default http://127.0.0.1:8000
  STAFF_PASSWORD   the demo password of the lead account (needed for the learning part)
  LEAD_EMAIL       default rohan.deshpande.fieldserve-demo@example.invalid

Part A talks to the MCP servers the way any MCP client does (JSON-RPC over HTTP at /mcp/<name>/mcp). The MCP library hides the reason of a refused call (it says only "Error executing tool"); the
reasons are covered by tests/unit/test_mcp_stubs.py. No sign-in travels
with those calls, so every server acts as `anonymous`: the audit proves the safe default (public knowledge only,
no writes). Part B reads the learning loop through the lead's own API and checks the numbers agree with each other.
Servers are mounted outside the production profile only: against a production profile Part A reports SKIP.
"""
import json
import os
import sys
from pathlib import Path

import httpx

sys.stdout.reconfigure(encoding="utf-8")
API = (os.environ.get("API_URL") or "http://127.0.0.1:8000").rstrip("/")
PASSWORD = os.environ.get("STAFF_PASSWORD") or ""
LEAD = os.environ.get("LEAD_EMAIL") or "rohan.deshpande.fieldserve-demo@example.invalid"
CONTRACTS = Path(__file__).resolve().parent.parent / "contracts" / "mcp"
EXTRA = {"toolbox": ["get_server_time"]}  # no contract file for it
http = httpx.Client(timeout=60)
results: list[bool] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    results.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""), flush=True)
    return bool(ok)


def rpc(server: str, method: str, params: dict | None = None):
    r = http.post(f"{API}/mcp/{server}/mcp", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                  headers={"Accept": "application/json, text/event-stream"})
    return r.status_code, (r.json() if r.content and r.headers.get("content-type", "").startswith("application/json") else {})


def call(server: str, tool: str, args: dict) -> tuple[bool, dict | str]:
    """(ok, answer). A refused call comes back as isError with a message, never as an HTTP failure."""
    status, body = rpc(server, "tools/call", {"name": tool, "arguments": args})
    result = body.get("result") or {}
    text = (result.get("content") or [{}])[0].get("text", "") if result else json.dumps(body)[:200]
    if status != 200 or result.get("isError") or "error" in body:
        return False, text
    try:
        return True, json.loads(text)
    except ValueError:
        return True, text


def part_a() -> None:
    print("A. MCP servers (called as an anonymous client)")
    status, _ = rpc("calculator", "tools/list")
    if status in (404, 405):
        print("  [SKIP] the servers are not mounted (production profile)")
        return
    for server in ("sms", "knowledge", "calculator", "toolbox"):
        want = set(EXTRA.get(server) or [t["name"] for t in json.loads((CONTRACTS / f"{server}-mcp.json").read_text("utf-8"))["tools"]])
        _, body = rpc(server, "tools/list")
        have = {t["name"] for t in (body.get("result") or {}).get("tools", [])}
        check(f"{server}: tools equal the contract", have == want, f"missing {sorted(want - have)}, extra {sorted(have - want)}")
    ok, out = call("calculator", "sum", {"numbers": [0.1, 0.2]})
    check("calculator: 0.1 + 0.2 is exactly 0.3", ok and out == {"result": 0.3}, str(out))
    ok, out = call("calculator", "percent", {"value": 1200, "percent": 18})
    check("calculator: 18 percent of 1200 is 216", ok and out == {"result": 216.0}, str(out))
    ok, out = call("calculator", "multiply", {"a": 2.345, "b": 3, "places": 2})
    check("calculator: rounds half up to the places asked", ok and out == {"result": 7.04}, str(out))
    ok, out = call("calculator", "divide", {"a": 1, "b": 0})
    check("calculator: dividing by zero is refused, not crashed", not ok, str(out)[:80])
    ok, out = call("calculator", "hours_to_sla", {"opened_at": "2026-12-25T08:00:00Z", "sla_hours": 24, "now": "2026-12-25T20:00:00Z"})
    check("calculator: hours left to the SLA", ok and out == {"hours_left": 12.0}, str(out))
    ok, out = call("toolbox", "get_server_time", {})
    check("toolbox: server time answers", ok and isinstance(out, dict) and str(out.get("now", "")).endswith("Z"), str(out))
    ok, out = call("knowledge", "search_documents", {"query": "detector error E202", "top_k": 3})
    hits = out.get("hits", []) if ok and isinstance(out, dict) else []
    check("knowledge: anonymous search answers", ok, f"{len(hits)} hits")
    check("knowledge: anonymous sees public documents only", all(h.get("doc_type") != "lesson" for h in hits))
    ok, out = call("knowledge", "get_section", {"chunk_id": "does-not-exist"})
    check("knowledge: an unknown section is refused", not ok, str(out)[:60])
    ok, out = call("knowledge", "propose_kb_entry", {"title": "x", "body": "y", "ticket_id": "t-x"})
    check("knowledge: an anonymous caller cannot propose an entry", not ok, str(out)[:70])
    ok, out = call("knowledge", "similar_work_orders", {"fault_id": "no-such-fault"})
    check("knowledge: similar cases for an unknown fault is an empty list", ok and out == {"cases": []}, str(out)[:60])
    ok, out = call("sms", "get_ticket", {"ticket_id": "no-such-ticket"})
    check("sms: reading an unknown ticket is refused", not ok, str(out)[:60])
    ok, out = call("sms", "create_ticket", {"customer_id": "c-x", "asset_id": "a-x", "summary": "audit"})
    check("sms: an anonymous caller cannot create a ticket (Tool Gateway)", not ok, str(out)[:80])
    ok, out = call("sms", "update_work_order_status", {"wo_id": "wo-x", "status": "cancelled"})
    check("sms: an anonymous caller cannot change a work order (Tool Gateway)", not ok, str(out)[:80])


def lead_headers() -> dict:
    r = http.post(f"{API}/api/v1/auth/login", json={"identifier": LEAD, "password": PASSWORD}, headers={"Idempotency-Key": "audit-login"})
    if r.status_code != 200 or "access_token" not in r.json():
        return {}
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def part_b(approve: bool) -> None:
    print("B. Self-learning loop (through the lead's API)")
    if not PASSWORD:
        print("  [SKIP] set STAFF_PASSWORD to read the learning loop")
        return
    h = lead_headers()
    if not check("lead signs in", bool(h)):
        return
    base = f"{API}/api/v1"
    over = http.get(f"{base}/learning/overview", headers=h)
    check("overview answers", over.status_code == 200, str(over.status_code))
    if over.status_code != 200:
        return
    o = over.json()
    funnel = {k: v for k, v in o["funnel"].items() if k not in ("stale", "lessons_waiting", "lessons_active")}
    print(f"       funnel: {funnel}   fast path on: {o['fast_path']['enabled']}   answers by tier: {o['answers_by_tier']}")
    report = http.get(f"{base}/learning/report", headers=h).json()
    check("report counts equal the overview funnel", report["counts"] == funnel, f"{report['counts']} vs {funnel}")
    cases = http.get(f"{base}/learning/cases", headers=h).json()["items"]
    check("case list answers", isinstance(cases, list), f"{len(cases)} cases")
    check("a case never carries personal data fields", not any({"customer_name", "phone", "email"} & set(c) for c in cases))
    check("no candidate is searchable", all(c.get("status") != "candidate" or not c.get("published_at") for c in cases))
    waiting = http.get(f"{base}/learning/approvals", headers=h).json()["items"]
    print(f"       waiting for the lead: {len(waiting)}")
    check("every waiting item passed the gates (status candidate or unpublished probation)", all(w["status"] in ("candidate", "probation") for w in waiting))
    check("suggestions only read (threshold and duplicates present)", set(o["suggestions"]) == {"threshold", "duplicates"})
    if approve and waiting:
        item = waiting[0]
        r = http.post(f"{base}/learning/approvals/{item['case_id']}/decide", json={"approve": True}, headers={**h, "Idempotency-Key": "audit-approve"})
        check(f"the lead approves {item['case_id']}", r.status_code == 200, f"{r.status_code} {r.text[:120]}")
        after = {c["case_id"]: c for c in http.get(f"{base}/learning/cases", headers=h).json()["items"]}
        check("the approved fix is now on probation", after.get(item["case_id"], {}).get("status") in ("probation", "active"),
              str(after.get(item["case_id"], {}).get("status")))
        left = [w["case_id"] for w in http.get(f"{base}/learning/approvals", headers=h).json()["items"]]
        check("it no longer waits for approval", item["case_id"] not in left)
    elif approve:
        print("  [INFO] nothing is waiting for approval (close a job with 'fixed' first)")


if __name__ == "__main__":
    part_a()
    part_b("--approve" in sys.argv)
    print(f"\n{sum(results)} of {len(results)} checks passed")
    raise SystemExit(0 if all(results) else 1)
