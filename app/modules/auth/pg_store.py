"""Users, certifications and refresh tokens in PostgreSQL (app.users, svc.engineer_skills, app.refresh_tokens).

Used whenever DATABASE_URL is set; service.py keeps the fixture store for runs without a database.
"""
import hashlib
import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

NO_EXPIRY = "2099-12-31"  # shown for a certificate with no end date
REUSE_GRACE = timedelta(seconds=10)  # two tabs refreshing at once is not theft

_USER = ("SELECT u.user_id, u.role, u.name, u.email, u.phone, u.password_hash, u.active, u.contact_id, "
         "u.engineer_id, c.customer_id FROM app.users u "
         "LEFT JOIN svc.customer_contacts c ON c.contact_id = u.contact_id")


class Duplicate(ValueError):
    """The email or phone already belongs to another user."""


def _row(row) -> dict:
    return {k: v for k, v in row._mapping.items() if v is not None}


def all_users(engine: Engine) -> list[dict]:
    with engine.connect() as conn:
        return [_row(r) for r in conn.execute(text(f"{_USER} ORDER BY u.created_at, u.user_id"))]


def get_user(engine: Engine, user_id: str) -> dict | None:
    with engine.connect() as conn:
        row = conn.execute(text(f"{_USER} WHERE u.user_id = :i"), {"i": user_id}).first()
    return _row(row) if row else None


def user_by_identifier(engine: Engine, identifier: str) -> dict | None:
    """The one active user whose email, or phone number, is this text (a phone matches whatever the punctuation).

    Email and phone belong to the same row, so either one finds the same account. Two accounts sharing a phone give
    no match at all: nobody may sign in as the wrong person."""
    who = identifier.strip().lower()
    digits = "".join(ch for ch in who if ch.isalnum())
    with engine.connect() as conn:
        rows = conn.execute(text(
            f"{_USER} WHERE u.active AND (lower(u.email) = :e OR (:d <> '' AND "
            "regexp_replace(lower(u.phone), '[^a-z0-9]', '', 'g') = :d)) LIMIT 2"), {"e": who, "d": digits}).all()
    return _row(rows[0]) if len(rows) == 1 else None


def save_user(engine: Engine, data: dict, user_id: str | None = None) -> dict:
    """Insert or update. A customer is linked to the service-system contact, an engineer to the engineer record,
    by the same email address."""
    fields = {k: v for k, v in data.items() if k in ("name", "role", "email", "phone", "active")}
    if fields.get("email"):
        fields["email"] = fields["email"].strip().lower()
    new_id = user_id or f"u-{uuid.uuid4().hex[:8]}"
    try:
        with engine.begin() as conn:
            if user_id is None:
                conn.execute(text(
                    "INSERT INTO app.users (user_id, role, name, email, phone, active) "
                    "VALUES (:user_id, :role, :name, :email, :phone, :active)"),
                    {"email": None, "phone": None, "active": True, **fields, "user_id": new_id})
            elif fields:
                sets = ", ".join(f"{k} = :{k}" for k in fields)  # names come from the fixed list above
                conn.execute(text(f"UPDATE app.users SET {sets} WHERE user_id = :user_id"),
                             {**fields, "user_id": new_id})
            conn.execute(text(
                "UPDATE app.users u SET contact_id = c.contact_id FROM svc.customer_contacts c "
                "WHERE u.user_id = :i AND u.role = 'customer' AND u.contact_id IS NULL "
                "AND lower(c.email) = lower(u.email)"), {"i": new_id})
            conn.execute(text(
                "UPDATE app.users u SET engineer_id = e.engineer_id FROM svc.engineers e "
                "WHERE u.user_id = :i AND u.role = 'engineer' AND u.engineer_id IS NULL "
                "AND lower(e.email) = lower(u.email)"), {"i": new_id})
            _add_engineer_record(conn, new_id)
            if fields.get("active") is False:
                _revoke_all(conn, new_id)
    except IntegrityError as exc:
        raise Duplicate("That email or phone is already used, or the role does not exist") from exc
    return get_user(engine, new_id)


def _add_engineer_record(conn, user_id: str) -> None:
    """An engineer added on the Team screen also needs a row in svc.engineers, or they cannot be certified or given
    a job. The screen has no depot field, so the first depot is used."""
    person = conn.execute(text("SELECT name, email, phone FROM app.users WHERE user_id = :i AND role = 'engineer' "
                               "AND engineer_id IS NULL"), {"i": user_id}).first()
    depot = conn.execute(text("SELECT depot_id FROM svc.depots ORDER BY depot_id LIMIT 1")).scalar()
    if person is None or depot is None:
        return
    conn.execute(text("INSERT INTO svc.engineers (engineer_id, depot_id, name, email, phone) "
                      "VALUES (:i, :d, :n, :e, :p) ON CONFLICT (engineer_id) DO NOTHING"),
                 {"i": user_id, "d": depot, "n": person.name, "e": person.email, "p": person.phone})
    conn.execute(text("UPDATE app.users SET engineer_id = :i WHERE user_id = :i"), {"i": user_id})


# ---------------- certifications ----------------
def _cert(row) -> dict:
    expires = row.cert_expires_on.isoformat() if row.cert_expires_on else NO_EXPIRY
    return {"cert_id": f"cert-{row.engineer_id}-{row.model_id}", "engineer_id": row.engineer_id,
            "model_id": row.model_id, "expires_on": expires}


def all_certifications(engine: Engine) -> list[dict]:
    with engine.connect() as conn:
        return [_cert(r) for r in conn.execute(text(
            "SELECT engineer_id, model_id, cert_expires_on FROM svc.engineer_skills ORDER BY 1, 2"))]


def save_certification(engine: Engine, data: dict, previous: dict | None = None) -> dict:
    values = {"e": data["engineer_id"], "m": data["model_id"], "d": date.fromisoformat(str(data["expires_on"]))}
    try:
        with engine.begin() as conn:
            if previous:
                conn.execute(text("DELETE FROM svc.engineer_skills WHERE engineer_id = :e AND model_id = :m"),
                             {"e": previous["engineer_id"], "m": previous["model_id"]})
            conn.execute(text(
                "INSERT INTO svc.engineer_skills (engineer_id, model_id, cert_expires_on) VALUES (:e, :m, :d) "
                "ON CONFLICT (engineer_id, model_id) DO UPDATE SET cert_expires_on = EXCLUDED.cert_expires_on"),
                values)
    except IntegrityError as exc:
        raise Duplicate("Unknown engineer or product model") from exc
    return {"cert_id": f"cert-{values['e']}-{values['m']}", "engineer_id": values["e"], "model_id": values["m"],
            "expires_on": values["d"].isoformat()}


# ---------------- refresh tokens (only the hash is stored) ----------------
def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _revoke_all(conn, user_id: str) -> None:
    # revoked_at in the past: the reuse grace time (a token spent a moment ago) must not apply to these
    conn.execute(text("UPDATE app.refresh_tokens SET revoked_at = now() - interval '1 day' "
                      "WHERE user_id = :u AND revoked_at IS NULL"), {"u": user_id})


class PgTokenStore:
    def __init__(self, engine: Engine):
        self.engine = engine

    def add(self, token_id: str, user_id: str, token: str, expires_at: datetime) -> None:
        # A dev-login user has no row in app.users, so nothing is stored for it (see service.use_refresh).
        with self.engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO app.refresh_tokens (token_id, user_id, token_hash, expires_at) "
                "SELECT :t, user_id, :h, :x FROM app.users WHERE user_id = :u"),
                {"t": token_id, "u": user_id, "h": _hash(token), "x": expires_at})

    def use(self, token_id: str, user_id: str, token: str, grace: timedelta | None = None) -> bool | None:
        """Spend a token once. True: good. False: revoked, or spent longer ago than the grace time. None: never stored.
        A token spent a moment ago still works (a reload that cut the answer off, two tabs at once): the browser may
        not have received the new one. Using a spent token again after the grace time signs the user out everywhere."""
        grace = REUSE_GRACE if grace is None else grace
        with self.engine.begin() as conn:
            row = conn.execute(text(
                "SELECT token_hash, revoked_at FROM app.refresh_tokens WHERE token_id = :t AND user_id = :u "
                "FOR UPDATE"), {"t": token_id, "u": user_id}).first()
            if row is None:
                return None
            if row.token_hash != _hash(token):
                return False
            if row.revoked_at is not None:
                if datetime.now(UTC) - row.revoked_at <= grace:
                    return True
                _revoke_all(conn, user_id)
                return False
            conn.execute(text("UPDATE app.refresh_tokens SET revoked_at = now() WHERE token_id = :t"), {"t": token_id})
        return True

    def revoke(self, token_id: str) -> None:
        with self.engine.begin() as conn:
            conn.execute(text("UPDATE app.refresh_tokens SET revoked_at = now() - interval '1 day' "
                              "WHERE token_id = :t"), {"t": token_id})


def roles(engine) -> dict[str, dict]:
    """Each role with the permissions it holds."""
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT r.role, r.description, p.permission FROM app.roles r "
            "LEFT JOIN app.role_permissions p USING (role) ORDER BY r.role, p.permission")).all()
    out: dict[str, dict] = {}
    for row in rows:
        entry = out.setdefault(row.role, {"role": row.role, "description": row.description, "permissions": []})
        if row.permission:
            entry["permissions"].append(row.permission)
    return out


def load_permissions(engine, source: list[dict]) -> None:
    """Set up the permissions of roles that have none yet. What is already there is left alone."""
    with engine.begin() as conn:
        for role in source:
            conn.execute(text("INSERT INTO app.roles (role, description) VALUES (:r, :d) ON CONFLICT DO NOTHING"),
                         {"r": role["role"], "d": role.get("description")})
            if conn.execute(text("SELECT 1 FROM app.role_permissions WHERE role = :r"), {"r": role["role"]}).first():
                continue
            for permission in role["permissions"]:
                conn.execute(text("INSERT INTO app.role_permissions (role, permission) VALUES (:r, :p)"),
                             {"r": role["role"], "p": permission})
