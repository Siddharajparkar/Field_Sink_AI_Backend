import pytest

from app.core.config_service import (
    ConfigNotSetError,
    InvalidValueError,
    MemoryConfigStore,
    StoredValue,
    UnknownKeyError,
)
from tests.support import Clock, make_config


def test_default_value_and_unset_todo_key():
    svc, _, _ = make_config()
    assert svc.get("auth.lockout_attempts") == 5
    assert svc.get("review.deadline_hours") == 48
    assert svc.get("approval.cost_threshold") is None
    with pytest.raises(ConfigNotSetError):
        svc.require("approval.cost_threshold")


def test_set_validates_type_bounds_and_key():
    svc, _, _ = make_config()
    with pytest.raises(InvalidValueError):
        svc.set("auth.lockout_attempts", "five", "admin")
    with pytest.raises(InvalidValueError):
        svc.set("auth.lockout_attempts", True, "admin")  # a boolean is not a number
    with pytest.raises(InvalidValueError):
        svc.set("auth.lockout_attempts", 0, "admin")  # below minimum
    with pytest.raises(InvalidValueError):
        svc.set("auth.lockout_attempts", 101, "admin")  # above maximum
    with pytest.raises(UnknownKeyError):
        svc.set("not.a.key", 1, "admin")
    with pytest.raises(InvalidValueError):
        svc.set("flags.offline_sync", 1, "admin")


def test_set_is_versioned_and_audited():
    svc, store, audit = make_config()
    assert svc.set("auth.lockout_attempts", 3, "admin", "tighter").version == 1
    assert svc.set("auth.lockout_attempts", 4, "admin").version == 2
    assert svc.describe("auth.lockout_attempts") == {"key": "auth.lockout_attempts", "value": 4, "version": 2}
    assert [h["version"] for h in store.history] == [1, 2]
    first = audit.entries[0]
    assert first.action == "config.set" and first.actor == "admin"
    assert first.before["value"] == 5 and first.after["value"] == 3
    assert first.inverse_op["value"] == 5


def test_hot_reload_within_60_seconds_without_restart():
    clock = Clock()
    svc, store, _ = make_config(clock=clock)
    assert svc.get("auth.lockout_attempts") == 5
    store.values["auth.lockout_attempts"] = StoredValue(9, 1)  # another process changed it
    assert svc.get("auth.lockout_attempts") == 5  # still cached
    clock.advance(60)
    assert svc.get("auth.lockout_attempts") == 9


def test_reload_interval_never_above_60():
    svc, _, _ = make_config()
    assert svc.reload_seconds <= 60
    big = type(svc)(svc.specs, MemoryConfigStore(), svc.audit, reload_seconds=3600)
    assert big.reload_seconds == 60
