"""Products, fault codes and safety tags, read from the database every time (task 698, M1).

A new code is a new row: no code change and no restart. `register` only ADDS what is missing and never changes an
existing row, so a document can never rename or re-grade a code the business already keeps. It runs with the backend
(app or worker) login; the ingest login has no rights on these tables, so the ingest_run job calls it with what the
parser found.
"""
import logging
import re
from collections.abc import Iterable

from sqlalchemy import Engine, text

log = logging.getLogger(__name__)

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_CODE = re.compile(r"^(?=.*\d)[A-Z0-9][A-Z0-9-]{1,15}$")  # same shape as the codes read from a photo


def products(engine: Engine) -> list[dict]:
    with engine.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(
            "SELECT model_id, name, family FROM svc.product_models ORDER BY model_id"))]


def fault_codes(engine: Engine, model_id: str | None = None) -> list[dict]:
    with engine.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(
            "SELECT fault_id, model_id, code, title, severity FROM svc.fault_codes "
            "WHERE CAST(:m AS text) IS NULL OR model_id = :m ORDER BY model_id, code"), {"m": model_id})]


def known_codes(engine: Engine, codes: Iterable[str], model_id: str | None = None) -> set[str]:
    """Which of these codes exist in the catalogue (for one model, when given)."""
    wanted = sorted({c.strip().upper() for c in codes})
    if not wanted:
        return set()
    with engine.connect() as conn:
        return {r.code for r in conn.execute(text(
            "SELECT DISTINCT upper(code) AS code FROM svc.fault_codes WHERE upper(code) = ANY(:c) "
            "AND (CAST(:m AS text) IS NULL OR model_id = :m)"), {"c": wanted, "m": model_id})}


def safety_tags(engine: Engine) -> list[str]:
    with engine.connect() as conn:
        return [r.tag for r in conn.execute(text("SELECT tag FROM app.safety_tags ORDER BY tag"))]


def register(engine: Engine, *, products: Iterable[dict] = (), codes: Iterable[dict] = (),
             tags: Iterable[str] = ()) -> dict:
    """Add new entries; returns how many of each were added and what was refused.
    products: {model_id, name, family?}; codes: {model_id, code, title?, severity?}; tags: names."""
    added = {"products": 0, "fault_codes": 0, "safety_tags": 0, "refused": []}
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('catalogue_register'))"))
        for item in products:
            model_id, name = str(item.get("model_id", "")), str(item.get("name", "")).strip()
            if not _ID.match(model_id) or not name:
                added["refused"].append(f"product {model_id or '?'}: needs an id and a name")
                continue
            added["products"] += conn.execute(text(
                "INSERT INTO svc.product_models (model_id, name, family) VALUES (:id, :n, :f) "
                "ON CONFLICT (model_id) DO NOTHING"), {"id": model_id, "n": name, "f": item.get("family")}).rowcount
        for item in codes:
            model_id, code = str(item.get("model_id", "")), str(item.get("code", "")).strip().upper()
            known_model = conn.execute(text("SELECT 1 FROM svc.product_models WHERE model_id = :m"),
                                       {"m": model_id}).first()
            if not _CODE.match(code) or not known_model:
                added["refused"].append(f"code {code or '?'}: bad code or unknown model {model_id or '?'}")
                continue
            added["fault_codes"] += conn.execute(text(
                "INSERT INTO svc.fault_codes (fault_id, model_id, code, title, severity) "
                "SELECT :id, :m, :c, :t, :s WHERE NOT EXISTS "
                "(SELECT 1 FROM svc.fault_codes WHERE model_id = :m AND upper(code) = :c) "
                "ON CONFLICT (fault_id) DO NOTHING"),
                {"id": f"f-{model_id}-{code}", "m": model_id, "c": code, "t": item.get("title"),
                 "s": item.get("severity")}).rowcount
        for tag in tags:
            tag = str(tag).strip().lower()
            if not _ID.match(tag):
                added["refused"].append(f"safety tag {tag or '?'}: letters, digits, - _ . only")
                continue
            added["safety_tags"] += conn.execute(text(
                "INSERT INTO app.safety_tags (tag_id, tag) VALUES (:id, :t) ON CONFLICT (tag) DO NOTHING"),
                {"id": f"tag-{tag}", "t": tag}).rowcount
    if added["refused"]:
        log.warning("catalogue entries refused: %s", added["refused"])
    return added
