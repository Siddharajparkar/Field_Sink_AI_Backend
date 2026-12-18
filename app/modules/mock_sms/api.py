"""The mock service system as its own web server (task 122): the stand-in for a client's service software.

Run it with `python -m app.modules.mock_sms`. Every call needs the key of SERVICE_SYSTEM_API_KEY in X-API-Key.
It reads and writes the service schema (`svc`); FieldServe can call it by setting SERVICE_SYSTEM_URL.
"""
import hmac
import os

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from app.modules.mock_sms import service as sms


class NewTicket(BaseModel):
    customer_id: str
    asset_id: str
    summary: str = Field(min_length=1, max_length=2000)


def create_app(api_key: str) -> FastAPI:
    if not api_key:
        raise RuntimeError("SERVICE_SYSTEM_API_KEY is not set; the mock service system does not run open")

    def check(x_api_key: str = Header(default="")) -> None:
        if not hmac.compare_digest(x_api_key.encode(), api_key.encode()):
            raise HTTPException(401, "Wrong or missing X-API-Key")

    app = FastAPI(title="Mock service system", version="1.0")
    guarded = [Depends(check)]
    limit = Query(50, ge=1, le=100)
    offset = Query(0, ge=0)

    def found(record, what: str):
        if record is None:
            raise HTTPException(404, f"{what} not found")
        return record

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/assets", dependencies=guarded)
    def assets(customer_id: str | None = None, limit: int = limit, offset: int = offset) -> list[dict]:
        return sms.list_assets(customer_id, limit, offset)

    @app.get("/assets/{asset_id}", dependencies=guarded)
    def asset(asset_id: str) -> dict:
        return found(sms.get_asset(asset_id), "Asset")

    @app.get("/assets/{asset_id}/history", dependencies=guarded)
    def history(asset_id: str, limit: int = limit, offset: int = offset) -> list[dict]:
        return sms.list_work_order_history(asset_id, limit, offset)

    @app.get("/assets/{asset_id}/contract", dependencies=guarded)
    def contract(asset_id: str) -> dict:
        return found(sms.get_contract(asset_id), "Contract")

    @app.get("/parts/{part_id}/stock", dependencies=guarded)
    def stock(part_id: str, depot_id: str | None = None) -> list[dict]:
        return sms.get_stock(part_id, depot_id)

    @app.get("/engineers", dependencies=guarded)
    def engineers(limit: int = limit, offset: int = offset) -> list[dict]:
        return sms.list_engineers(limit, offset)

    @app.get("/engineers/{engineer_id}", dependencies=guarded)
    def engineer(engineer_id: str) -> dict:
        return found(sms.get_engineer(engineer_id), "Engineer")

    @app.get("/tickets", dependencies=guarded)
    def tickets(status: str | None = None, limit: int = limit, offset: int = offset) -> list[dict]:
        return sms.list_tickets(limit, offset, status=status)

    @app.post("/tickets", dependencies=guarded, status_code=201)
    def create_ticket(body: NewTicket) -> dict:
        try:
            return sms.create_ticket(body.customer_id, body.asset_id, body.summary)
        except IntegrityError as exc:
            raise HTTPException(422, "Unknown customer_id or asset_id") from exc

    @app.get("/tickets/{ticket_id}", dependencies=guarded)
    def ticket(ticket_id: str) -> dict:
        return found(sms.get_ticket(ticket_id), "Ticket")

    @app.get("/work-orders", dependencies=guarded)
    def work_orders(ticket_id: str | None = None, status: str | None = None, limit: int = limit,
                    offset: int = offset) -> list[dict]:
        return sms.list_work_orders(limit, offset, ticket_id=ticket_id, status=status)

    @app.get("/work-orders/{wo_id}", dependencies=guarded)
    def work_order(wo_id: str) -> dict:
        return found(sms.get_work_order(wo_id), "Work order")

    return app


def from_environment() -> FastAPI:
    return create_app(os.environ.get("SERVICE_SYSTEM_API_KEY", ""))
