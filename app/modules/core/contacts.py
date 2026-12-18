"""Customer contacts in svc.customer_contacts."""
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from app.core.ids import sortable_id

FIELDS = ("customer_id", "name", "email", "phone", "is_signoff")


class NotFound(LookupError):
    pass


class Invalid(ValueError):
    pass


def _contact(row) -> dict:
    return {"contact_id": row.contact_id, "customer_id": row.customer_id, "name": row.name or "",
            "email": row.email or "", "phone": row.phone or "", "is_signoff": row.is_signoff}


def all_contacts(engine: Engine) -> list[dict]:
    with engine.connect() as conn:
        return [_contact(r) for r in conn.execute(text("SELECT * FROM svc.customer_contacts ORDER BY contact_id"))]


def _values(body: dict) -> dict:
    if not body.get("name") or not body.get("customer_id"):
        raise Invalid("name and customer_id are required")
    return {key: body.get(key) if key != "is_signoff" else bool(body.get(key)) for key in FIELDS}


def create(engine: Engine, body: dict) -> dict:
    values = {"contact_id": sortable_id("ct"), **_values(body)}
    try:
        with engine.begin() as conn:
            return _contact(conn.execute(text(
                "INSERT INTO svc.customer_contacts (contact_id, customer_id, name, email, phone, is_signoff) "
                "VALUES (:contact_id, :customer_id, :name, :email, :phone, :is_signoff) RETURNING *"), values).first())
    except IntegrityError as exc:
        raise Invalid("unknown customer_id") from exc


def update(engine: Engine, contact_id: str, body: dict) -> dict:
    try:
        with engine.begin() as conn:
            row = conn.execute(text(
                "UPDATE svc.customer_contacts SET customer_id = :customer_id, name = :name, email = :email, "
                "phone = :phone, is_signoff = :is_signoff WHERE contact_id = :contact_id RETURNING *"),
                {"contact_id": contact_id, **_values(body)}).first()
    except IntegrityError as exc:
        raise Invalid("unknown customer_id") from exc
    if row is None:
        raise NotFound(f"Contact not found: {contact_id}")
    return _contact(row)
