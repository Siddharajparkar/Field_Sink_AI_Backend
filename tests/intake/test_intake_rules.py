"""Task 314 unit tests: the priority rules, with the values that are in config/registry.yaml."""
import pytest

from app.modules.agents.graphs.intake.rules import CONFIG_KEY, decide
from tests.support import make_config

RULES = make_config()[0].require(CONFIG_KEY)


def level(severity="Major", safety=False, outage=False, hours=None):
    return decide(RULES, severity=severity, safety_risk=safety, full_outage=outage, response_hours=hours).level


@pytest.mark.parametrize("severity, wanted", [
    ("Critical", "P1"), ("Major", "P2"), ("Minor", "P3"), ("Info", "P4"),  # the words in the real catalogue
    ("high", "P2"), ("medium", "P3"), ("low", "P4"),  # the words in the shared fixtures
    (None, "P2"), ("", "P2"), ("something new", "P2"),  # unknown severity counts as Major
])
def test_the_fault_severity_sets_the_level(severity, wanted):
    assert level(severity) == wanted


@pytest.mark.parametrize("severity", ["Critical", "Major", "Minor", "Info", None])
def test_a_safety_concern_is_always_p1(severity):
    assert level(severity, safety=True) == "P1"


def test_a_short_sla_raises_one_level_and_a_longer_one_does_not():
    assert level("Minor", hours=4) == "P2"
    assert level("Minor", hours=4.5) == level("Minor", hours=8) == level("Minor", hours=None) == "P3"


def test_a_full_outage_raises_one_level():
    assert level("Info", outage=True) == "P3"


def test_both_together_raise_one_level_and_never_above_p1():
    assert level("Minor", outage=True, hours=4) == "P2"
    assert level("Critical", outage=True, hours=4) == "P1"


def test_the_stored_word_and_the_reasons():
    found = decide(RULES, severity="Minor", safety_risk=False, full_outage=True, response_hours=4)
    assert found.name == "high"
    assert found.reasons == ["fault severity Minor", "contract response time 4 h", "machine completely out of use"]
