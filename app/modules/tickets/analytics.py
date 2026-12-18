"""Numbers about the chat, speed, ratings and the new features (tasks 382, 215, 678). Counted, never estimated."""
from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction

_CHATS = text(
    "SELECT count(*) AS started, count(*) FILTER (WHERE ticket_id IS NOT NULL) AS became_ticket "
    "FROM app.chat_threads h WHERE EXISTS (SELECT 1 FROM app.chat_messages m WHERE m.thread_id = h.thread_id "
    "AND m.role = 'user')")
# where the unfinished chats stopped: the assistant's last words, first line
_DROPS = text(
    "SELECT split_part(last.text, chr(10), 1) AS step, count(*) AS chats FROM app.chat_threads h "
    "CROSS JOIN LATERAL (SELECT m.text FROM app.chat_messages m WHERE m.thread_id = h.thread_id "
    "AND m.role = 'assistant' ORDER BY m.created_at DESC, m.message_id DESC LIMIT 1) AS last "
    "WHERE h.ticket_id IS NULL GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 5")
_MINUTES = text(
    "SELECT avg(extract(epoch FROM t.created_at - s.first_at) / 60) FROM app.chat_threads h "
    "JOIN svc.tickets t ON t.ticket_id = h.ticket_id "
    "CROSS JOIN LATERAL (SELECT min(m.created_at) AS first_at FROM app.chat_messages m "
    "WHERE m.thread_id = h.thread_id) AS s WHERE t.created_at >= s.first_at")
_STARS = text(
    "SELECT to_char(date_trunc('week', at), 'YYYY-MM-DD') AS week, avg((payload->>'stars')::numeric) AS stars, "
    "count(*) AS ratings FROM svc.ticket_events WHERE payload->>'stars' IS NOT NULL "
    "AND at >= now() - interval '8 weeks' GROUP BY 1 ORDER BY 1")
_FEATURES = text(
    "SELECT (SELECT count(*) FROM app.retrieval_logs WHERE tier IN ('fast1', 'fast2')) AS fast_hits, "
    "(SELECT avg((NOT agrees)::int) FROM app.shadow_runs) AS shadow_disagreement, "
    "(SELECT count(*) FROM app.case_links) AS duplicates_linked, "
    "(SELECT count(*) FROM app.resolved_cases) AS cases, "
    "(SELECT count(*) FROM svc.ticket_events WHERE type = 'repeat_fault') AS repeat_faults, "
    "(SELECT count(*) FROM svc.ticket_events WHERE type = 'proof.flag') AS proof_flags")


def overview(engine: Engine) -> dict:
    with rls_transaction(engine, RlsContext.system()) as conn:
        chats = conn.execute(_CHATS).first()
        drops = conn.execute(_DROPS).all()
        minutes = conn.execute(_MINUTES).scalar()
        stars = conn.execute(_STARS).all()
        features = conn.execute(_FEATURES).first()
        evaluation = conn.execute(text("SELECT metrics FROM app.eval_runs ORDER BY started_at DESC LIMIT 1")).scalar()
    disagreement = features.shadow_disagreement
    return {"chats_started": chats.started, "chats_with_ticket": chats.became_ticket,
            "drop_offs": [{"step": r.step[:120], "chats": r.chats} for r in drops],
            "minutes_to_ticket": None if minutes is None else round(float(minutes), 1),
            "ratings_by_week": [{"week": r.week, "stars": round(float(r.stars), 2), "ratings": r.ratings} for r in stars],
            "fast_path_hits": features.fast_hits,
            "shadow_disagreement": None if disagreement is None else round(float(disagreement), 3),
            "cases": features.cases, "duplicates_linked": features.duplicates_linked,
            "repeat_faults": features.repeat_faults, "proof_flags": features.proof_flags,
            "evaluation": evaluation}
