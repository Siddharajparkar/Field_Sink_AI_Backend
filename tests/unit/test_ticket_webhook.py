import json

import pytest

from app.modules.tickets import webhook as wh

SECRET = "test-only-value"
BODY = json.dumps({"event": "ticket.created", "ticket_id": "t-1", "created_at": "2026-12-16T09:00:00Z"}).encode()


def ok(**over):
    args = {"secret": SECRET, "body": BODY, "signature": wh.sign(SECRET, BODY), "timestamp": "1000",
            "enqueue": lambda t, p: f"{t}:{p['ticket_id']}", "now": lambda: 1000.0}
    args.update(over)
    return wh.accept(**args)


def test_good_request_queues_a_triage_job():
    assert ok() == "triage_ticket:t-1"


@pytest.mark.parametrize("over", [
    {"signature": "sha256=00"}, {"signature": None}, {"secret": "other"}, {"secret": ""},
    {"timestamp": "100"}, {"timestamp": "abc"}, {"timestamp": None},
    {"body": b"{}", "signature": wh.sign(SECRET, b"{}")},
    {"body": b"not json", "signature": wh.sign(SECRET, b"not json")},
])
def test_bad_requests_are_rejected_and_queue_nothing(over):
    queued = []
    with pytest.raises(wh.WebhookRejected):
        ok(enqueue=lambda t, p: queued.append(t), **over)
    assert queued == []
