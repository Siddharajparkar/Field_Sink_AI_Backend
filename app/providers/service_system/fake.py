"""Fake service system: reads the shared fixtures (C7)."""
import json
from pathlib import Path

IS_FAKE = True
FIXTURES = Path(__file__).resolve().parents[3] / "fixtures"


def _load(name: str) -> list[dict]:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class FakeServiceSystem:
    def __init__(self):
        self.tickets = {t["ticket_id"]: t for t in _load("tickets")}
        self.assets = {a["asset_id"]: a for a in _load("assets")}
        self.work_orders = {w["wo_id"]: w for w in _load("work_orders")}

    def get_ticket(self, ticket_id: str) -> dict | None:
        return self.tickets.get(ticket_id)

    def get_asset(self, asset_id: str) -> dict | None:
        return self.assets.get(asset_id)

    def get_work_order(self, wo_id: str) -> dict | None:
        return self.work_orders.get(wo_id)

    def create_ticket(self, customer_id: str, asset_id: str, summary: str) -> dict:
        ticket = {"ticket_id": f"t-{len(self.tickets) + 1}", "customer_id": customer_id,
                  "asset_id": asset_id, "fault_id": None, "status": "new", "priority": "medium",
                  "summary": summary, "created_at": "2026-11-29T00:00:00Z"}
        self.tickets[ticket["ticket_id"]] = ticket
        return ticket


def create() -> FakeServiceSystem:
    return FakeServiceSystem()
