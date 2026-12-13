"""Pure rules of the learning loop: personal data, fingerprint, lesson check, confidence."""
import pytest

from app.modules.feedback.service import confidence, lesson_is_faithful
from app.modules.learning.pii import has_personal_data, redact
from app.modules.learning.summary import CaseSummary, fingerprint
from app.modules.retrieval.fastpath.service import symptom_match

NAMES = ["Asha Verma", "Northgate Airport"]


@pytest.mark.parametrize("raw", [
    "Call Asha Verma about it", "asha said it stopped", "mail asha.v@example.com", "phone +91 98765 43210",
    "ring 022-2345-6789", "Mr. Kapoor opened the panel", "see https://x.example.invalid/a", "at Northgate Airport"])
def test_personal_data_is_removed(raw):
    clean = redact(raw, NAMES)
    assert clean != raw
    for secret in ("Asha", "asha", "Verma", "Kapoor", "98765", "2345", "example", "Northgate"):
        assert secret not in clean


@pytest.mark.parametrize("raw", ["Fault E126 on HI-SCAN 6040", "Torque 12 Nm, part P-10023", "Belt 2 runs at 0.2 m/s"])
def test_technical_text_is_left_alone(raw):
    assert not has_personal_data(raw, NAMES)


def test_the_fingerprint_ignores_case_punctuation_and_spacing_but_not_content():
    base = fingerprint("m1", "f1", "Loose connector J4.", "Reconnect J4")
    assert fingerprint("M1", "F1", "loose  connector j4", "reconnect J4!") == base
    assert fingerprint("m1", "f1", "Loose connector J5", "Reconnect J4") != base
    assert fingerprint("m2", "f1", "Loose connector J4", "Reconnect J4") != base


def test_the_summary_refuses_a_missing_fix():
    with pytest.raises(ValueError):
        CaseSummary(model_id="m", fault_id="f", root_cause="worn belt", fix_steps=[])


def test_a_lesson_may_only_use_the_engineers_words_and_numbers():
    facts = "Tried and failed: replace relay. Cause: connector J4 loose. What fixed it: reseated connector J4."
    assert lesson_is_faithful("Replace relay failed; connector J4 loose, reseated connector J4.", facts)
    assert not lesson_is_faithful("The power supply capacitor had burned out.", facts)  # invented cause
    assert not lesson_is_faithful("Connector J9 loose, reseated connector.", facts)  # invented number
    assert not lesson_is_faithful("Connector J4 not loose, reseated connector J4.", facts)  # turned around
    assert not lesson_is_faithful("", facts)


def test_confidence_and_symptom_match():
    assert confidence(1, 0, False) < 0.7
    assert confidence(20, 0, False) > confidence(1, 0, False)
    assert confidence(5, 1, True) < confidence(5, 1, False)
    assert symptom_match("belt does not move", "the belt will not move at all") > 0.5
    assert symptom_match("", "belt") is None
