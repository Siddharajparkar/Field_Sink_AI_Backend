"""The repeat-fault block: earlier repairs, and a fix that failed on this ticket is never proposed again."""
from sqlalchemy import text

from app.modules.agents.graphs.copilot.graph import factual_answer
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_copilot_api import as_engineer
from tests.integration.test_end_to_end import (  # noqa: F401  (world is a fixture)
    API,
    CUSTOMER,
    auth,
    login,
    one,
    raise_ticket,
    work_the_queue,
    world,
)


def test_seen_before_is_for_staff_on_that_ticket(world):  # noqa: F811
    client, admin = world
    ticket = raise_ticket(client, "The chiller is not cooling")
    work_the_queue()
    eng = as_engineer(client, admin)
    with admin.begin() as c:
        c.execute(text("UPDATE svc.tickets SET fault_id = (SELECT fault_id FROM svc.fault_codes LIMIT 1) "
                       "WHERE ticket_id = :t AND fault_id IS NULL"), {"t": ticket})
    found = client.get(f"{API}/tickets/{ticket}/seen-before", headers=eng)
    assert found.status_code == 200, found.text
    assert set(found.json()) == {"times", "past_repairs", "worked", "failed", "already_tried", "pitfalls"}
    customer = auth(login(client, **CUSTOMER))
    assert client.get(f"{API}/tickets/{ticket}/seen-before", headers=customer).status_code == 403


def test_the_copilot_never_repeats_a_fix_that_failed():
    facts = {"job": {"summary": "No cooling", "serial_no": "S1"}, "fault": {"code": "E1", "title": "t", "severity": "high"},
             "advice": {"already_tried": [{"case_id": "c1", "fix": "Reset the unit"}],
                        "worked": [{"case_id": "c1", "fix": "Reset the unit", "successes": 3, "occurrences": 4},
                                   {"case_id": "c2", "fix": "Replace the sensor", "successes": 1, "occurrences": 1}]}}
    answer = factual_answer("What fixes this?", facts)
    assert "Already tried on this job, did not work:\n- Reset the unit" in answer
    assert "Fix that worked before (1 confirmed, seen 1 time(s)): Replace the sensor" in answer
