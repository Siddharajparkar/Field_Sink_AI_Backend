"""Database-backed mock Service Management System (SMS) facade.

Other modules (including the sms-mcp server) call these functions instead of
querying ``svc`` tables directly. When no DATABASE_URL is configured, the
existing FakeServiceSystem remains the development/test adapter.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import quote
from uuid import uuid4

from sqlalchemy import Engine, text

from app.core.deps import get_engine
from app.db.rls import RlsContext, rls_transaction
from app.providers.service_system.fake import FakeServiceSystem


def _engine_or_none() -> Engine | None:
    return get_engine()


def _one(engine: Engine, statement: str, params: dict[str, Any]) -> dict[str, Any] | None:
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text(statement), params).mappings().first()
        return dict(row) if row is not None else None


def _remote(path: str) -> Any:
    """Ask the service system over its API (SERVICE_SYSTEM_URL); None when it has no such record."""
    request = urllib.request.Request(os.environ["SERVICE_SYSTEM_URL"].rstrip("/") + path,
                                     headers={"X-API-Key": os.environ.get("SERVICE_SYSTEM_API_KEY", "")})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def _many(engine: Engine, statement: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    with rls_transaction(engine, RlsContext.system()) as conn:
        return [dict(row) for row in conn.execute(text(statement), params).mappings().all()]


def get_asset(asset_id: str | None = None, *, serial_no: str | None = None,
              qr_code: str | None = None) -> dict[str, Any] | None:
    """Return one asset by its primary id, serial number, or QR code."""
    if asset_id and os.environ.get("SERVICE_SYSTEM_URL"):
        return _remote(f"/assets/{quote(asset_id, safe='')}")
    engine = _engine_or_none()
    if engine is None:
        fake = FakeServiceSystem()
        if asset_id:
            return fake.get_asset(asset_id)
        # The Phase 0 fake exposes the asset fixture through its internal mapping.
        return next((a for a in fake.assets.values()
                     if (serial_no and a.get("serial_no") == serial_no)
                     or (qr_code and a.get("qr_code") == qr_code)), None)
    clauses, params = [], {}
    if asset_id:
        clauses.append("asset_id = :asset_id")
        params["asset_id"] = asset_id
    if serial_no:
        clauses.append("serial_no = :serial_no")
        params["serial_no"] = serial_no
    if qr_code:
        clauses.append("qr_code = :qr_code")
        params["qr_code"] = qr_code
    if not clauses:
        raise ValueError("Provide asset_id, serial_no, or qr_code")
    return _one(engine, f"SELECT * FROM svc.assets WHERE {' OR '.join(clauses)} LIMIT 1", params)


def list_assets(customer_id: str | None = None, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
    _validate_page(limit, offset)
    engine = _engine_or_none()
    if engine is None:
        return []
    where = "WHERE s.customer_id = :c" if customer_id else ""
    return _many(engine, f"SELECT a.*, s.customer_id FROM svc.assets a JOIN svc.sites s USING (site_id) {where} "
                         "ORDER BY a.asset_id LIMIT :limit OFFSET :offset",
                 {"c": customer_id, "limit": limit, "offset": offset})


def get_contract(asset_id: str) -> dict[str, Any] | None:
    """Return the service contract associated with an asset."""
    if os.environ.get("SERVICE_SYSTEM_URL"):
        return _remote(f"/assets/{quote(asset_id, safe='')}/contract")
    engine = _engine_or_none()
    if engine is None:
        return None  # contract fixtures are not part of the Phase 0 fake adapter
    return _one(engine, "SELECT * FROM svc.contracts WHERE asset_id = :asset_id LIMIT 1",
                {"asset_id": asset_id})


def get_stock(part_id: str, depot_id: str | None = None) -> list[dict[str, Any]]:
    """Return stock for a part, optionally restricted to one depot."""
    if os.environ.get("SERVICE_SYSTEM_URL"):
        depot = f"?depot_id={quote(depot_id, safe='')}" if depot_id else ""
        return _remote(f"/parts/{quote(part_id, safe='')}/stock{depot}") or []
    engine = _engine_or_none()
    if engine is None:
        raise RuntimeError("Stock lookup requires DATABASE_URL and the seeded svc.stock table")
    params: dict[str, Any] = {"part_id": part_id}
    where = "part_id = :part_id"
    if depot_id:
        where += " AND depot_id = :depot_id"
        params["depot_id"] = depot_id
    return _many(engine, f"SELECT * FROM svc.stock WHERE {where} ORDER BY depot_id", params)


def get_engineer(engineer_id: str) -> dict[str, Any] | None:
    """Return an engineer and their current skills."""
    engine = _engine_or_none()
    if engine is None:
        return None
    engineer = _one(engine, "SELECT * FROM svc.engineers WHERE engineer_id = :id",
                    {"id": engineer_id})
    if engineer is None:
        return None
    engineer["skills"] = _many(
        engine,
        "SELECT * FROM svc.engineer_skills WHERE engineer_id = :id ORDER BY model_id",
        {"id": engineer_id},
    )
    return engineer


def list_engineers(limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
    """List active engineers with bounded pagination."""
    _validate_page(limit, offset)
    engine = _engine_or_none()
    if engine is None:
        return []
    return _many(engine,
                 "SELECT * FROM svc.engineers ORDER BY engineer_id LIMIT :limit OFFSET :offset",
                 {"limit": limit, "offset": offset})


def get_ticket(ticket_id: str) -> dict[str, Any] | None:
    engine = _engine_or_none()
    if engine is None:
        return FakeServiceSystem().get_ticket(ticket_id)
    return _one(engine, "SELECT * FROM svc.tickets WHERE ticket_id = :id", {"id": ticket_id})


def list_tickets(limit: int = 50, offset: int = 0, *, status: str | None = None) -> list[dict[str, Any]]:
    _validate_page(limit, offset)
    engine = _engine_or_none()
    if engine is None:
        return []
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where = ""
    if status:
        where = "WHERE status = :status"
        params["status"] = status
    return _many(engine,
                 f"SELECT * FROM svc.tickets {where} ORDER BY created_at DESC, ticket_id LIMIT :limit OFFSET :offset",
                 params)


def get_ticket_history(ticket_id: str, limit: int = 100) -> list[dict[str, Any]]:
    _validate_page(limit, 0)
    engine = _engine_or_none()
    if engine is None:
        return []
    return _many(engine,
                 "SELECT * FROM svc.ticket_events WHERE ticket_id = :id ORDER BY at, event_id LIMIT :limit",
                 {"id": ticket_id, "limit": limit})


def get_work_order(wo_id: str) -> dict[str, Any] | None:
    engine = _engine_or_none()
    if engine is None:
        return FakeServiceSystem().get_work_order(wo_id)
    return _one(engine, "SELECT * FROM svc.work_orders WHERE wo_id = :id", {"id": wo_id})


def list_work_orders(limit: int = 50, offset: int = 0, *, ticket_id: str | None = None,
                     status: str | None = None) -> list[dict[str, Any]]:
    _validate_page(limit, offset)
    engine = _engine_or_none()
    if engine is None:
        return []
    clauses, params = [], {"limit": limit, "offset": offset}
    if ticket_id:
        clauses.append("ticket_id = :ticket_id")
        params["ticket_id"] = ticket_id
    if status:
        clauses.append("status = :status")
        params["status"] = status
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return _many(engine,
                 f"SELECT * FROM svc.work_orders {where} ORDER BY created_at DESC, wo_id LIMIT :limit OFFSET :offset",
                 params)


def list_work_order_history(asset_id: str | None = None, limit: int = 50,
                            offset: int = 0) -> list[dict[str, Any]]:
    _validate_page(limit, offset)
    engine = _engine_or_none()
    if engine is None:
        return []
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where = ""
    if asset_id:
        where = "WHERE asset_id = :asset_id"
        params["asset_id"] = asset_id
    return _many(engine,
                 f"SELECT * FROM svc.work_orders_history {where} ORDER BY closed_at DESC NULLS LAST, history_id LIMIT :limit OFFSET :offset",
                 params)


def create_ticket(customer_id: str, asset_id: str, summary: str) -> dict[str, Any]:
    """Create a ticket in the service-system database; Fake adapter in no-DB mode."""
    if not summary or not summary.strip():
        raise ValueError("summary must not be empty")
    engine = _engine_or_none()
    if engine is None:
        return FakeServiceSystem().create_ticket(customer_id, asset_id, summary.strip())

    ticket_id = f"TKT-{uuid4().hex[:12].upper()}"
    statement = text(
        "INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, status, priority, summary, created_at) "
        "VALUES (:ticket_id, :customer_id, :asset_id, 'new', 'medium', :summary, now()) RETURNING *"
    )
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(statement, {
            "ticket_id": ticket_id,
            "customer_id": customer_id,
            "asset_id": asset_id,
            "summary": summary.strip(),
        }).mappings().one()
        return dict(row)


def _validate_page(limit: int, offset: int) -> None:
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    if offset < 0:
        raise ValueError("offset must be zero or greater")
