"""Task 311 unit tests: reading facts out of the customer's words."""
import json

import pytest

from app.modules.agents.graphs.intake import understand as u
from app.providers.llm.fake import FakeLLM

SCANNER = {"asset_id": "AST-0001", "serial_no": "64HR-2142", "qr_code": "QR-AST-0001-64HR-2142",
           "model_id": "HI-SCAN-6040-2IS-HR", "model_name": "HI-SCAN 6040-2is HR"}
MONITOR = {"asset_id": "AST-0118", "serial_no": "X3-0001", "qr_code": None,
           "model_id": "INTELLIVUE-X3", "model_name": "IntelliVue X3"}
FAULTS = [{"fault_id": "X-102", "code": "PH-102", "title": "Battery", "severity": "Minor"},
          {"fault_id": "X-126", "code": "E126", "title": "Time-out", "severity": "Critical"}]


class BrokenLLM:
    def complete(self, messages, *, model=None):
        raise TimeoutError("no model")


@pytest.mark.parametrize("text, wanted", [
    ("My scanner is not working", "report_fault"), ("I want to raise a ticket", "report_fault"),
    ("There is smoke", "report_fault"), ("The monitor screen keeps flickering", "report_fault"),
    ("What is the status of my ticket?", "ticket_status"), ("any news on TKT-1", "ticket_status"),
    ("hello", "other"), ("How do I clean the belt rollers?", "other"),
])
def test_intent_without_a_usable_model(text, wanted):
    assert u.intent(FakeLLM(), text) == wanted
    assert u.intent(BrokenLLM(), text) == wanted


def test_the_model_decides_the_intent_when_its_answer_is_valid():
    assert u.intent(FakeLLM(['```json\n{"intent": "ticket_status"}\n```']), "and the scanner?") == "ticket_status"
    assert u.intent(FakeLLM(['{"intent": "delete_everything"}']), "it is broken") == "report_fault"
    assert u.intent(FakeLLM(['["report_fault"]']), "hello") == "other"


@pytest.mark.parametrize("text, wanted", [
    ("serial 64hr-2142 is down", ["AST-0001"]), ("AST0118", ["AST-0118"]), ("the intellivue x3", ["AST-0118"]),
    ("QR-AST-0001-64HR-2142", ["AST-0001"]), ("AST-00011", []), ("my machine", []),
])
def test_assets_named(text, wanted):
    assert [a["asset_id"] for a in u.assets_named(text, [SCANNER, MONITOR])] == wanted


def test_an_unknown_serial_number_is_noticed():
    assert u.unknown_identifier("64HR-9999 does not start", [SCANNER])
    assert not u.unknown_identifier("64HR-2142 shows PH-102", [SCANNER])


@pytest.mark.parametrize("text, wanted", [
    ("it shows PH-102", "PH-102"), ("ph102", "PH-102"), ("code PH 102 on screen", "PH-102"), ("e126!", "E126"),
    ("E1266", None), ("no code", None),
])
def test_known_codes(text, wanted):
    assert (u.known_code(text, FAULTS) or {}).get("code") == wanted


def test_unlisted_codes():
    assert u.unlisted_code("error code is E999", asked=False) == "E999"
    assert u.unlisted_code("the 6040 is loud", asked=False) is None  # a model number, not a code
    assert u.unlisted_code("E999", asked=False) is None and u.unlisted_code("E999", asked=True) == "E999"


@pytest.mark.parametrize("text, wanted", [
    ("no code", True), ("there is no error code", True), ("it does not show any code", True), ("code is blank", True),
    ("the machine is not working error", False), ("not cooling, error code E02", False),
])
def test_no_code_shown(text, wanted):
    assert bool(u.NO_CODE.search(text)) is wanted


@pytest.mark.parametrize("text, wanted", [
    ("there is smoke coming out", True), ("operator got an electric shock", True), ("not cooling and smoking", True),
    ("no smoke", False), ("no smoke or fire", False), ("nobody was hurt", False), ("it isn't dangerous", False),
    ("the belt is slow", False),
])
def test_hazard_words(text, wanted):
    assert u.hazard(text) is wanted


@pytest.mark.parametrize("text, wanted", [
    ("yes", True), ("Yes, sparks", True), ("no", False), ("No, nobody was hurt", False), ("no but it sparks", True),
    ("not sure", True), ("no idea", True), ("there is no risk", False), ("the belt stopped", None),
])
def test_the_safety_answer(text, wanted):
    assert u.safety_answer(text) is wanted


@pytest.mark.parametrize("text, wanted", [
    ("it is completely down", True), ("it won't start", True), ("out of service", True),
    ("it still works", False), ("not completely down", False), ("it is noisy", None),
])
def test_full_outage(text, wanted):
    assert u.outage(text) is wanted


def test_a_problem_description_needs_content():
    assert u.describes_problem("The belt stops after ten seconds")
    for empty in ("my machine is broken", "I want to report a problem", "hello"):
        assert not u.describes_problem(empty)
    assert not u.describes_problem("HI-SCAN 6040-2is HR", SCANNER)  # only the machine's name


def test_the_models_code_must_be_in_the_customers_text():
    answer = {"describes_problem": True, "error_code": "E126", "no_code_shown": False, "safety_risk": "yes",
              "full_outage": None}
    seen = u.extract(FakeLLM([json.dumps(answer)]), "belt stops, shows e-126")
    assert seen == {"describes_problem": True, "error_code": "E126", "no_code": False, "safety_risk": False,
                    "full_outage": False}
    assert u.extract(FakeLLM([json.dumps(answer)]), "belt stops")["error_code"] is None
    assert u.extract(BrokenLLM(), "belt stops")["describes_problem"] is False


def test_a_suggested_fault_must_be_in_the_catalogue():
    assert u.suggest_fault(FakeLLM(['{"fault_id": "X-102"}']), "battery low", FAULTS)["severity"] == "Minor"
    assert u.suggest_fault(FakeLLM(['{"fault_id": "X-999"}']), "battery low", FAULTS) is None
    assert u.suggest_fault(FakeLLM(), "battery low", []) is None


def test_confirm_and_cancel_words():
    for yes in ("yes", "Yes please", "ok, go ahead", "Correct."):
        assert u.YES.match(yes), yes
    for other in ("yes but the code is E02", "no", "maybe"):
        assert not u.YES.match(other), other
    assert u.is_cancel("Cancel it please") and not u.is_cancel("the belt will not stop")
