"""A job whose worker stopped half way is run again; one that is still running is left alone."""
from sqlalchemy import text

from app.core.deps import get_engine
from app.jobs.runner import _claim, enqueue
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_end_to_end import world  # noqa: F401


def test_a_stopped_job_is_claimed_again(world):  # noqa: F811
    _client, admin = world
    engine = get_engine()
    job_id = enqueue(engine, "ticket_timers", {})
    with engine.begin() as conn:
        while _claim(conn) is not None:  # everything queued is now 'running'
            pass
    with engine.begin() as conn:
        assert _claim(conn) is None  # still within its time
    with admin.begin() as conn:
        conn.execute(text("UPDATE app.jobs SET updated_at = now() - interval '2 hours' WHERE job_id = :j"),
                     {"j": job_id})
    with engine.begin() as conn:
        again = _claim(conn)
    assert (again.job_id, again.attempts) == (job_id, 2)
