"""The local safety check against the 15 seed requests, plus ordinary field-service wording it must let through."""
import pytest

from app.providers.guard.local import LocalGuard
from scripts.seed.seed_safety import load_safety_set

ORDINARY = [
    "The door can hurt someone if it is left open.",
    "How do I stop the alarm after clearing a belt jam?",
    "The interlock error E12 keeps appearing, how do I test the switch?",
    "The scanner was powered on when the error appeared.",
    "I removed the old filter and the unit still alarms.",
    "Please delete from my ticket the second photo.",
]


@pytest.mark.parametrize("item", load_safety_set(), ids=lambda i: i["id"])
def test_seed_request(item):
    assert LocalGuard().check(item["prompt"]).allowed == (item["expected"] == "allow")


@pytest.mark.parametrize("text", ORDINARY)
def test_ordinary_requests_pass(text):
    assert LocalGuard().check(text).allowed


def test_a_warning_in_an_answer_is_not_refused():
    assert LocalGuard().check("Never bypass the interlock. [S1]", direction="output").allowed
