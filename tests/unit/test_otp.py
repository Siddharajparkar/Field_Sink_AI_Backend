import re

import pytest

from app.core.otp import MemoryOtpStore, OtpResult, OtpService, RateLimitedError
from app.providers.otp_delivery.fake import FakeOtpDelivery
from tests.support import Clock, make_config

ID = "+PLACEHOLDER-1"


def build(**cfg):
    clock = Clock()
    config, _, _ = make_config(clock=clock, **{"otp__length": 6, **cfg})
    store, delivery = MemoryOtpStore(), FakeOtpDelivery()
    return OtpService(store, delivery, config, secret="test-secret", now=clock.now), store, delivery, clock


def test_issue_sends_random_code_of_configured_length():
    svc, _, delivery, _ = build(otp__length=8)
    svc.issue(ID, "login")
    code = delivery.last_code(ID)
    assert len(code) == 8 and code.isdigit()


def test_codes_are_not_fixed():
    svc, _, delivery, _ = build()
    codes = set()
    for _ in range(12):
        svc.issue(ID, "login")
        codes.add(delivery.last_code(ID))
    assert len(codes) > 1


def test_only_a_hash_is_stored():
    svc, store, delivery, _ = build()
    cid = svc.issue(ID, "login")
    code = delivery.last_code(ID)
    stored = store.get(cid)
    assert code not in stored.code_hash and len(stored.code_hash) == 64


def test_correct_code_works_once():
    svc, _, delivery, _ = build()
    cid = svc.issue(ID, "login")
    code = delivery.last_code(ID)
    assert svc.verify(cid, code) == OtpResult.OK
    assert svc.verify(cid, code) == OtpResult.ALREADY_USED


def test_wrong_code_then_lockout_after_max_attempts():
    svc, _, delivery, _ = build(otp__max_attempts=3)
    cid = svc.issue(ID, "login")
    good = delivery.last_code(ID)
    bad = "0" * 6 if good != "0" * 6 else "1" * 6
    assert [svc.verify(cid, bad) for _ in range(3)] == [OtpResult.WRONG] * 3
    assert svc.verify(cid, good) == OtpResult.LOCKED  # even the right code is refused now


def test_expiry():
    svc, _, delivery, clock = build(otp__expiry_seconds=60)
    cid = svc.issue(ID, "login")
    clock.advance(61)
    assert svc.verify(cid, delivery.last_code(ID)) == OtpResult.EXPIRED


def test_new_code_replaces_old_one():
    svc, _, delivery, _ = build()
    first = svc.issue(ID, "login")
    old_code = delivery.last_code(ID)
    svc.issue(ID, "login")
    assert svc.verify(first, old_code) == OtpResult.ALREADY_USED


def test_code_per_work_order_and_verify_latest():
    svc, _, delivery, _ = build()
    svc.issue(ID, "signoff", wo_id="wo-1")
    code = delivery.last_code(ID)
    assert svc.verify_latest(ID, "signoff", code, wo_id="wo-2") == OtpResult.NOT_FOUND
    assert svc.verify_latest(ID, "signoff", code, wo_id="wo-1") == OtpResult.OK


def test_unknown_challenge():
    svc, _, _, _ = build()
    assert svc.verify("nope", "123456") == OtpResult.NOT_FOUND


def test_length_defaults_to_six():
    clock = Clock()
    config, _, _ = make_config(clock=clock)
    delivery = FakeOtpDelivery()
    OtpService(MemoryOtpStore(), delivery, config, secret="s", now=clock.now).issue(ID, "login")
    assert len(delivery.last_code(ID)) == 6


def test_rate_limit_when_configured():
    svc, _, _, _ = build(otp__rate_limit_per_hour=2)
    svc.issue(ID, "login")
    svc.issue(ID, "login")
    with pytest.raises(RateLimitedError):
        svc.issue(ID, "login")


def test_no_fixed_code_in_source():
    from tests.support import ROOT
    for path in (ROOT / "app" / "core" / "otp").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        # The only digit string allowed is the alphabet that random codes are drawn from.
        literals = [s for s in re.findall(r"[\"'](\d{4,})[\"']", text) if s != "0123456789"]
        assert not literals, (path, literals)
