"""How much one user may ask the assistants (settings bot.rate_limit and bot.block_pause): a number of messages a
minute and a day, and a pause after repeated blocked messages."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction

_ASKED = ("SELECT m.created_at FROM app.chat_messages m JOIN app.chat_threads h USING (thread_id) "
          "WHERE h.user_id = :u AND m.role = 'user' AND m.created_at > :since UNION ALL "
          "SELECT m.created_at FROM app.copilot_messages m JOIN app.copilot_sessions s USING (session_id) "
          "WHERE s.user_id = :u AND m.role = 'user' AND m.created_at > :since")


def busy_line() -> str:
    return get_config_service().require("bot.limit_replies")["busy"]


def _paused(refusals: list[datetime], now: datetime, rules: dict) -> bool:
    """`blocked` refusals within `window_minutes` of each other pause the assistant for `pause_minutes`."""
    many, window = int(rules["blocked"]), timedelta(minutes=rules["window_minutes"])
    pause = timedelta(minutes=rules["pause_minutes"])
    return any(refusals[i + many - 1] - refusals[i] <= window and now - refusals[i + many - 1] < pause
               for i in range(len(refusals) - many + 1))


def stopped(engine: Engine, user_id: str, now: datetime | None = None) -> str | None:
    """The line to answer with instead of the assistant, or None when the user may ask."""
    config = get_config_service()
    limit, block = config.require("bot.rate_limit"), config.require("bot.block_pause")
    lines = config.require("bot.limit_replies")
    now = now or datetime.now(UTC)
    with rls_transaction(engine, RlsContext.system()) as conn:
        since = now - timedelta(minutes=block["window_minutes"] + block["pause_minutes"])
        refusals = list(conn.execute(text("SELECT at FROM app.audit_log WHERE actor = :u AND action = 'safety.refused' "
                                          "AND at > :since ORDER BY at"), {"u": user_id, "since": since}).scalars())
        if _paused(refusals, now, block):
            return lines["paused"]
        asked = list(conn.execute(text(_ASKED), {"u": user_id, "since": now - timedelta(days=1)}).scalars())
    last_minute = sum(at > now - timedelta(minutes=1) for at in asked)
    return lines["rate"] if last_minute >= limit["per_minute"] or len(asked) >= limit["per_day"] else None
