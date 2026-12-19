"""The verifier counts the Copilot writes into its trace rows are read back as the hallucination tracking numbers."""
import json

from sqlalchemy import text

from app.core.deps import get_engine
from app.modules.retrieval import answer_quality
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_end_to_end import world  # noqa: F401  (world is a fixture)


def _step(admin, run, step, notes):
    with admin.begin() as c:
        c.execute(text("INSERT INTO app.agent_runs (run_id, graph, status) VALUES (:r, 'copilot_cited', 'completed') "
                       "ON CONFLICT DO NOTHING"), {"r": run})
        c.execute(text("INSERT INTO app.agent_steps (step_id, run_id, node, tokens, detail) "
                       "VALUES (:s, :r, 'cited_answer', 0, CAST(:d AS jsonb))"),
                  {"s": step, "r": run, "d": json.dumps({"status": "completed", "notes": notes})})


def test_the_verifier_counts_are_read_from_the_trace(world):  # noqa: F811
    _client, admin = world
    _step(admin, "r-1", "s-1", {"verifier": "passed", "attempts": 1})
    _step(admin, "r-2", "s-2", {"verifier": "passed", "attempts": 2})
    _step(admin, "r-3", "s-3", {"verifier": "rejected", "attempts": 2, "problems": ["not in the cited source: 9"]})
    with admin.begin() as c:  # a step with no verifier note, and an old one, are not counted
        c.execute(text("INSERT INTO app.agent_steps (step_id, run_id, node, tokens, detail) "
                       "VALUES ('s-4', 'r-1', 'cited_answer', 0, CAST('{\"status\": \"completed\"}' AS jsonb))"))
        c.execute(text("INSERT INTO app.agent_steps (step_id, run_id, node, tokens, detail, created_at) VALUES "
                       "('s-5', 'r-1', 'cited_answer', 0, CAST('{\"notes\": {\"verifier\": \"rejected\"}}' AS jsonb), "
                       "now() - interval '30 days')"))
    report = answer_quality.tracked(get_engine(), days=7)
    assert report["answers_checked"] == 3
    assert (report["passed_first_try"], report["passed_after_retry"], report["rejected"]) == (1, 1, 1)
    assert report["caught_rate"] == round(2 / 3, 3) and report["rejected_rate"] == round(1 / 3, 3)
