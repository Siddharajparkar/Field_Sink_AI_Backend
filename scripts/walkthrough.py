"""Walk one ticket through the whole job against a RUNNING API, logging in as real users. PASS or FAIL per step.

Use it while `scripts/local_demo.py` is running:
    uv run python scripts/walkthrough.py --password <the printed staff password>
Customer raises a ticket in chat, triage offers it, that engineer does the work, the customer reviews it.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import httpx

FAILS: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   ({detail})"))
    if not ok:
        FAILS.append(name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    ap.add_argument("--password", default=os.environ.get("SEED_DEMO_PASSWORD"), help="the staff password")
    ap.add_argument("--customer", default="sunil.naidu.westerngateway@example.invalid")
    ap.add_argument("--phone", default="91-90000-74989")
    ap.add_argument("--lead", default="rohan.deshpande.fieldserve-demo@example.invalid")
    # a real fault code of that customer's machine, so that triage can identify it
    ap.add_argument("--problem", default="64DV-0825 is not working, it shows error E230")
    args = ap.parse_args()
    if not args.password:
        ap.error("give --password (printed by local_demo.py)")
    base = args.base.rstrip("/") + "/api/v1"
    c = httpx.Client(timeout=30)

    def login(email: str, secret: str) -> dict | None:
        # one form for everyone: the server uses the phone for a customer and the password for staff
        r = c.post(f"{base}/auth/login", json={"email": email, "password": secret, "phone": secret})
        return {"Authorization": "Bearer " + r.json()["access_token"]} if r.status_code == 200 else None

    cust, lead = login(args.customer, args.phone), login(args.lead, args.password)
    check("customer and lead log in", bool(cust and lead), "wrong password or phone")
    if not (cust and lead):
        return 1

    thread = c.post(f"{base}/chat/threads", headers=cust, json={}).json()["thread_id"]

    def say(text: str) -> str:
        c.post(f"{base}/chat/threads/{thread}/messages", headers=cust, json={"text": text}).raise_for_status()
        return c.get(f"{base}/chat/threads/{thread}", headers=cust).json()["messages"][-1]["text"]

    reply, tid = say(args.problem), None
    if "Please confirm" in reply:
        say("yes")
        tid = c.get(f"{base}/chat/threads/{thread}", headers=cust).json()["ticket_id"]
    check("customer raises a ticket in chat", bool(tid), reply[:200])
    if not tid:
        return 1

    status = "new"
    for _ in range(40):
        status = c.get(f"{base}/tickets/{tid}", headers=cust).json()["status"]
        if status not in ("new", "triaged"):
            break
        time.sleep(1)
    if status == "awaiting_approval":
        items = c.get(f"{base}/approvals", headers=lead, params={"status": "pending", "limit": 50}).json()["items"]
        approval = next(a for a in items if a["ticket_id"] == tid)
        r = c.post(f"{base}/approvals/{approval['approval_id']}/decide", headers=lead, json={"decision": "approve"})
        check("lead approves the cost", r.status_code == 200, r.text[:200])
        status = c.get(f"{base}/tickets/{tid}", headers=cust).json()["status"]
    check("triage offers the job to an engineer", status == "offered", f"status {status}")

    events = c.get(f"{base}/tickets/{tid}/timeline", headers=lead).json()["items"]
    offered = [e["payload"]["engineer_id"] for e in events if e["type"] == "offer.sent"]
    users = c.get(f"{base}/admin/users", headers=lead, params={"role": "engineer", "limit": 50}).json()["items"]
    email = next((u["email"] for u in users if offered and u.get("engineer_id") == offered[-1]), None)
    eng = login(email, args.password) if email else None
    check("the chosen engineer logs in", bool(eng), str(offered))
    if not eng:
        return 1
    jobs = c.get(f"{base}/engineer/jobs", headers=eng, params={"limit": 50}).json()["items"]
    job = next((j for j in jobs if j["ticket_id"] == tid and j.get("offer_id")), None)
    check("engineer sees the offer", bool(job), str(jobs)[:200])
    if not job:
        return 1
    wo, oid = job["wo_id"], job["offer_id"]

    check("customer cannot accept an engineer offer (403)",
          c.post(f"{base}/engineer/offers/{oid}/accept", headers=cust).status_code == 403)
    for name, path, body, ok in (
            ("engineer accepts the offer", f"/engineer/offers/{oid}/accept", None, (200,)),
            ("engineer starts the job", f"/engineer/jobs/{wo}/start", None, (200,)),
            ("engineer saves notes", f"/jobs/{wo}/notes", {"text": "replaced the failed part and tested"}, (200, 201)),
            ("engineer gets a draft log", f"/jobs/{wo}/draft-log", None, (200,)),
            ("engineer asks for the review", f"/jobs/{wo}/request-review", None, (202,))):
        r = c.post(f"{base}{path}", headers=eng, json=body)
        check(name, r.status_code in ok, r.text[:200])

    mine = c.get(f"{base}/notifications", headers=cust, params={"limit": 50}).json()["items"]
    check("customer has a 'review requested' notice", any(n["kind"] == "review.requested" for n in mine), str(mine)[:200])
    check("lead cannot send the customer's review (403)",
          c.post(f"{base}/jobs/{wo}/review", headers=lead, json={"stars": 5, "fixed": True}).status_code == 403)
    r = c.post(f"{base}/jobs/{wo}/review", headers=cust, json={"stars": 5, "text": "Good work", "fixed": True})
    check("customer review closes the ticket", r.status_code == 200 and r.json().get("status") == "closed", r.text[:200])
    board = c.get(f"{base}/lead/board", headers=lead)
    check("lead board answers", board.status_code == 200, board.text[:200])
    print("\nFAILED: " + ", ".join(FAILS) if FAILS else "\nALL STEPS PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
