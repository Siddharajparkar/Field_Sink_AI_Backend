"""When a learned case leaves probation (K5, S-4)."""
from app.modules.learning.service import ready_to_activate

RULES = {"min_successes": 2, "probation_days": 14}


def test_one_success_is_not_enough():
    assert not ready_to_activate(1, 0, 3, **RULES)


def test_enough_followed_successes_activate():
    assert ready_to_activate(2, 0, 1, **RULES)
    assert ready_to_activate(3, 1, 1, **RULES)  # failures are judged by the demotion rule, not here


def test_quiet_days_with_one_success_and_no_failure_activate():
    assert ready_to_activate(1, 0, 14, **RULES)
    assert not ready_to_activate(1, 1, 30, **RULES)  # a failure: wait for more evidence
    assert not ready_to_activate(0, 0, 30, **RULES)  # never tried: nothing proven
    assert not ready_to_activate(1, 0, None, **RULES)  # not published yet


def test_the_day_rule_can_be_switched_off():
    assert not ready_to_activate(1, 0, 400, min_successes=2, probation_days=0)
