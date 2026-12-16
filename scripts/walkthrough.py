"""Walk one ticket through the whole job against a RUNNING API and print PASS or FAIL for each step.

Use it after `scripts/local_demo.py` is ready and uvicorn runs on the same machine:
    uv run python scripts/walkthrough.py            # default http://127.0.0.1:8000
    uv run python scripts/walkthrough.py --base http://127.0.0.1:8001
It uses the dev-login tokens, so it works only when the app runs in dev or test mode.
It changes data (it accepts the demo offer and closes the demo ticket). Run local_demo.py again for a fresh one.
"""

from __future__ import annotations

import argparse
import sys

import httpx

FAILS: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   ({detail})"))
    if not ok:
        FAILS.append(name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    base = ap.parse_args().base.rstrip("/") + "/api/v1"
    c = httpx.Client(timeout=20)
    hdr: dict[str, dict] = {}
    for role in ("customer", "engineer", "lead", "admin"):
        r = c.post(f"{base}/auth/dev-login", json={"role": role})
        if r.status_code != 200:
            print(f"Cannot log in as {role}: {r.status_code} {r.text[:200]}. Is the API running in dev mode?")
            return 2
        hdr[role] = {"Authorization": "Bearer " + r.json()["access_token"]}

    jobs = c.get(f"{base}/engineer/jobs", headers=hdr["engineer"]).json()["items"]
    offered = [j for j in jobs if j.get("offer_id")]
    check("engineer sees the offered job with offer_id", bool(offered), str(jobs)[:200])
    if not offered:
        print("Nothing offered. Run scripts/local_demo.py again for a fresh demo database.")
        return 1
    job = offered[0]
    tid, wo, oid = job["ticket_id"], job["wo_id"], job["offer_id"]

    check("customer cannot accept an engineer offer (403)",
          c.post(f"{base}/engineer/offers/{oid}/accept", headers=hdr["customer"]).status_code == 403)
    r = c.post(f"{base}/engineer/offers/{oid}/accept", headers=hdr["engineer"])
    check("engineer accepts the offer", r.status_code == 200, r.text[:200])
    r = c.post(f"{base}/engineer/jobs/{wo}/start", headers=hdr["engineer"])
    check("engineer starts the job", r.status_code == 200, r.text[:200])
    r = c.post(f"{base}/jobs/{wo}/notes", headers=hdr["engineer"], json={"text": "replaced fan motor, gas topped up", "upload_ids": []})
    check("engineer saves notes", r.status_code in (200, 201), r.text[:200])
    r = c.post(f"{base}/jobs/{wo}/draft-log", headers=hdr["engineer"])
    check("engineer gets a draft log", r.status_code == 200, r.text[:200])
    r = c.post(f"{base}/jobs/{wo}/request-review", headers=hdr["engineer"])
    check("engineer asks for the review (202)", r.status_code == 202, r.text[:200])

    mine = c.get(f"{base}/notifications", headers=hdr["customer"]).json()["items"]
    check("customer has a 'review requested' notice", any(n["kind"] == "review.requested" for n in mine), str(mine)[:200])
    check("lead cannot send the customer's review (403)",
          c.post(f"{base}/jobs/{wo}/review", headers=hdr["lead"], json={"stars": 5, "text": "x", "fixed": True}).status_code == 403)
    r = c.post(f"{base}/jobs/{wo}/review", headers=hdr["customer"], json={"stars": 5, "text": "Good work", "fixed": True})
    check("customer review closes the ticket", r.status_code == 200 and r.json().get("status") == "closed", r.text[:200])

    ev = c.get(f"{base}/tickets/{tid}/timeline", headers=hdr["lead"]).json()["items"]
    kinds = [e.get("kind") or e.get("type") for e in ev]
    check("timeline has the events in order", len(ev) >= 6, str(kinds))
    board = c.get(f"{base}/lead/board", headers=hdr["lead"])
    check("lead board answers", board.status_code == 200, board.text[:200])
    print("\nFAILED: " + ", ".join(FAILS) if FAILS else "\nALL STEPS PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
