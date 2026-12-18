"""When an engineer can take a job: shift hours, leave, jobs already booked and special certificates.

Shifts come from svc.engineer_availability. A row that ends when it starts means off, on leave or in training.
A day without a row uses the default shift from the settings. Every number here is a setting (config/registry.yaml,
keys assignment.*), and times are read in the configured time zone, not the server's.
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import Connection, text

from app.core.deps import get_config_service

Interval = tuple[datetime, datetime]


@dataclass(frozen=True)
class Rules:
    zone: timezone
    shift_start: time
    shift_end: time
    days_ahead: int
    default_job_hours: float
    max_offers: int
    rank_order: tuple[str, ...]


def rules() -> Rules:
    get = get_config_service().require
    offset = datetime.strptime(get("assignment.timezone_offset"), "%z").tzinfo
    return Rules(zone=offset,
                 shift_start=time.fromisoformat(get("assignment.shift_start")),
                 shift_end=time.fromisoformat(get("assignment.shift_end")),
                 days_ahead=get("assignment.days_ahead"),
                 default_job_hours=float(get("assignment.default_job_hours")),
                 max_offers=get("assignment.max_offers"),
                 rank_order=tuple(get("assignment.rank_order")))


def first_free(windows: list[Interval], busy: list[Interval], hours: float, not_before: datetime) -> datetime | None:
    """The earliest start inside one of the working windows with `hours` free. A job longer than a whole shift
    needs a whole free shift and is booked at its start."""
    for start, end in sorted(windows):
        length = min(timedelta(hours=hours), end - start)
        at = max(start, not_before)
        for busy_from, busy_to in sorted(busy):
            if busy_to <= at or busy_from >= at + length:
                continue
            at = busy_to
        if length and at + length <= end:
            return at
    return None


def windows_for(rows: list[Interval], days: list[date], cfg: Rules) -> list[Interval]:
    """The working windows of one engineer over `days`, from their roster rows."""
    by_day: dict[date, list[Interval]] = {}
    for start, end in rows:
        by_day.setdefault(start.astimezone(cfg.zone).date(), []).append((start, end))
    out: list[Interval] = []
    for day in days:
        if day in by_day:
            out += [(s.astimezone(cfg.zone), e.astimezone(cfg.zone)) for s, e in by_day[day] if e > s]
        else:
            out.append((datetime.combine(day, cfg.shift_start, cfg.zone), datetime.combine(day, cfg.shift_end, cfg.zone)))
    return out


def on_shift_hours(now: datetime, cfg: Rules) -> bool:
    return cfg.shift_start <= now.astimezone(cfg.zone).time() < cfg.shift_end


def rosters(conn: Connection, first: date, last: date, cfg: Rules) -> dict[str, list[Interval]]:
    rows = conn.execute(text("SELECT engineer_id, starts_at, ends_at FROM svc.engineer_availability "
                             "WHERE starts_at >= :a AND starts_at < :b"),
                        {"a": datetime.combine(first, time.min, cfg.zone),
                         "b": datetime.combine(last + timedelta(days=1), time.min, cfg.zone)})
    out: dict[str, list[Interval]] = {}
    for r in rows:
        out.setdefault(r.engineer_id, []).append((r.starts_at, r.ends_at))
    return out


def booked(conn: Connection, except_wo: str | None, cfg: Rules) -> dict[str, list[Interval]]:
    """Time already taken: the engineer's open work orders and the ones offered to them and not yet answered."""
    rows = conn.execute(text(
        "SELECT engineer_id, scheduled_at, est_hours, wo_id FROM svc.work_orders "
        "WHERE engineer_id IS NOT NULL AND scheduled_at IS NOT NULL AND status NOT IN ('closed', 'cancelled') "
        "UNION ALL SELECT o.engineer_id, w.scheduled_at, w.est_hours, w.wo_id FROM app.offers o "
        "JOIN svc.work_orders w ON w.wo_id = o.wo_id "
        "WHERE o.status = 'pending' AND w.scheduled_at IS NOT NULL AND w.status NOT IN ('closed', 'cancelled')"))
    out: dict[str, list[Interval]] = {}
    for r in rows:
        if r.wo_id != except_wo:
            hours = float(r.est_hours or cfg.default_job_hours)
            out.setdefault(r.engineer_id, []).append((r.scheduled_at, r.scheduled_at + timedelta(hours=hours)))
    return out


def required_certificates(conn: Connection, fault_id: str | None) -> set[str]:
    """Every certificate any root cause of this fault asks for. The cause is not known before the visit."""
    if not fault_id:
        return set()
    rows = conn.execute(text("SELECT required_certs FROM svc.root_causes WHERE fault_id = :f "
                             "AND required_certs IS NOT NULL"), {"f": fault_id})
    return {code.strip() for r in rows for code in r.required_certs.split(";") if code.strip()}


def held_certificates(conn: Connection) -> dict[str, dict[str, date]]:
    """engineer -> certificate -> the date it expires, for certificates marked valid."""
    out: dict[str, dict[str, date]] = {}
    for r in conn.execute(text("SELECT engineer_id, cert_code, expires_on FROM svc.engineer_certifications "
                               "WHERE status = 'valid'")):
        out.setdefault(r.engineer_id, {})[r.cert_code] = r.expires_on or date.max
    return out


def availability(conn: Connection, engineer_id: str, first: date, cfg: Rules) -> list[dict]:
    """One row per day from `first` over the booking horizon, as the engineer is planned."""
    days = [first + timedelta(days=n) for n in range(cfg.days_ahead + 1)]
    rows = rosters(conn, days[0], days[-1], cfg).get(engineer_id, [])
    out = []
    for day in days:
        windows = windows_for(rows, [day], cfg)
        entry = {"date": day.isoformat(), "working": bool(windows)}
        if windows:
            entry |= {"start": f"{min(w[0] for w in windows):%H:%M}", "end": f"{max(w[1] for w in windows):%H:%M}"}
        out.append(entry)
    return out


def set_day(conn: Connection, engineer_id: str, day: date, working: bool, start: time, end: time, cfg: Rules) -> None:
    """Replaces the roster rows of that day with one row; a zero-length row means off."""
    begin = datetime.combine(day, time.min, cfg.zone)
    conn.execute(text("DELETE FROM svc.engineer_availability WHERE engineer_id = :e AND starts_at >= :a "
                      "AND starts_at < :b"), {"e": engineer_id, "a": begin, "b": begin + timedelta(days=1)})
    starts = datetime.combine(day, start, cfg.zone) if working else begin
    conn.execute(text("INSERT INTO svc.engineer_availability (availability_id, engineer_id, starts_at, ends_at) "
                      "VALUES (:i, :e, :a, :b)"),
                 {"i": f"av-{engineer_id}-{day.isoformat()}", "e": engineer_id, "a": starts,
                  "b": datetime.combine(day, end, cfg.zone) if working else starts})
