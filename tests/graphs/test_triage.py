"""The Triage graph with the Fake model: diagnosis, the model's calculator work, Python's check and when it gives up."""
import json

from app.modules.agents import registry
from app.modules.agents.graphs.triage.graph import check_estimate
from app.modules.agents.graphs.triage.tools import Calculator
from app.providers.llm.fake import FakeLLM

FAN = {"fault_id": "f1", "code": "E101", "title": "Unit not cooling", "severity": "high", "hours": [1, 3],
       "parts": [{"part_no": "FAN-1", "name": "Fan", "qty": 2, "unit_cost": 120.5}]}
LEAK = {"fault_id": "f2", "code": "E300", "title": "Water leaking", "severity": "low", "hours": [1], "parts": []}


def run(summary, llm=None, rate=40, faults=(FAN, LEAK), priority="medium", calculator=None):
    graph = registry.get_graph("triage", llm=llm or FakeLLM(), calculator=calculator)
    return graph.invoke({"summary": summary, "priority": priority, "faults": list(faults), "labour_rate": rate,
                         "max_retries": 2, "max_rounds": 8})["action"]


class Counting(Calculator):
    def __init__(self):
        super().__init__()
        self.calls = []

    def run(self, tool, args):
        self.calls.append(tool)
        return super().run(tool, args)


GOOD = {"hours": 2.0, "labour": 80.0, "parts_total": 241.0, "total": 321.0,
        "parts": [{"part_no": "FAN-1", "total": 241.0}]}


def test_the_estimate_is_hours_times_rate_plus_parts():
    action = run("The chiller is not cooling")
    assert action == {"type": "route", "fault_id": "f1", "priority": "high", "est_cost": 321.0, "est_hours": 2.0,
                      "parts": [{"part_no": "FAN-1", "qty": 2}]}


def test_every_number_of_the_estimate_comes_from_a_calculator_call():
    calculator = Counting()
    assert run("The chiller is not cooling", calculator=calculator)["est_cost"] == 321.0
    assert calculator.calls == ["sum", "multiply", "divide", "sum", "multiply", "sum"]


def test_a_wrong_estimate_is_caught_by_python_and_the_model_works_it_again():
    wrong = json.dumps({"estimate": {**GOOD, "total": 999.0}})
    llm = FakeLLM([wrong])  # first answer is wrong; the stand-in then works it properly
    calculator = Counting()
    assert run("The chiller is not cooling", llm=llm, calculator=calculator)["est_cost"] == 321.0
    assert any("failed this check" in str(m["content"]) for m in llm.calls[-1])


def test_an_estimate_that_never_checks_out_goes_to_a_person():
    llm = FakeLLM([json.dumps({"estimate": {**GOOD, "total": 999.0}})] * 3)
    action = run("The chiller is not cooling", llm=llm)
    assert action["type"] == "needs_review" and "add up" in action["reason"]
    gives_up = run("The chiller is not cooling", llm=FakeLLM(["no idea"] * 40))
    assert gives_up["type"] == "needs_review" and "could not be worked out" in gives_up["reason"]


def test_a_tool_that_is_not_allowed_is_refused():
    assert "not a tool you may use" in Calculator().run("eval", {"a": 1})["error"]
    assert "error" in Calculator().run("divide", {"a": 1, "b": 0})  # the model is told, it is not thrown


def test_when_the_model_cannot_be_reached_the_ticket_goes_to_a_person_not_into_an_error():
    class Down:
        def complete(self, messages, *, model=None):
            raise TimeoutError("model down")

    for text in ("something odd in the plant room", "The chiller is not cooling"):  # no fault found / fault found
        action = run(text, llm=Down())
        assert action["type"] == "needs_review" and "could not be reached" in action["reason"]


def test_the_fault_code_in_the_text_wins():
    assert run("Panel shows E300, not cooling")["fault_id"] == "f2"


def test_the_model_may_choose_only_a_known_fault():
    llm = FakeLLM(['{"fault_id": "made-up"}', '{"fault_id": "f2"}'])
    assert run("something odd in the plant room", llm=llm)["fault_id"] == "f2"
    assert sum("FAULTS:" in str(call[1]["content"]) for call in llm.calls) == 2  # asked twice, then the calculator


def test_unclear_descriptions_go_to_a_person():
    for llm in (FakeLLM(), FakeLLM(['{"fault_id": null}'])):
        action = run("something odd in the plant room", llm=llm)
        assert action["type"] == "needs_review" and "identified" in action["reason"]


def test_missing_facts_go_to_a_person_not_to_a_guess():
    assert "labour rate" in run("not cooling", rate=None)["reason"]
    no_price = {**FAN, "parts": [{"part_no": "X", "name": "x", "qty": 1, "unit_cost": None}]}
    assert "no price" in run("not cooling", faults=[no_price])["reason"]
    assert "hours" in run("not cooling", faults=[{**FAN, "hours": []}])["reason"]


def test_the_checker_catches_a_wrong_total_or_part():
    estimate = {**GOOD, "parts": [{**FAN["parts"][0], "total": 241.0}]}
    assert check_estimate(estimate, FAN, 40) is None
    assert "average" in check_estimate({**estimate, "hours": 3.0}, FAN, 40)
    assert "line total" in check_estimate({**estimate, "parts": [{**FAN["parts"][0], "total": 1.0}]}, FAN, 40)
    assert "labour" in check_estimate({**estimate, "labour": 1.0}, FAN, 40)
    assert "add up" in check_estimate({**estimate, "total": 1.0}, FAN, 40)
    assert "parts differ" in check_estimate({**estimate, "parts": []}, FAN, 40)


def test_when_unsure_the_closest_known_fault_goes_to_the_lead_marked_as_a_guess():
    passages = [{"chunk_id": "other-doc:1", "text": "x"}, {"chunk_id": "fault-f2:rc1", "text": "Leak found\nCause: worn seal"}]
    graph = registry.get_graph("triage", llm=FakeLLM(['{"fault_id": null}']))
    action = graph.invoke({"summary": "odd leak in the plant room", "priority": "medium", "faults": [FAN, LEAK],
                           "labour_rate": 40, "max_retries": 2, "passages": passages})["action"]
    assert action["type"] == "needs_review" and action["fault_id"] == "f2" and action["guessed"] is True
    assert "identified" in action["reason"] and "E300" in action["reason"]
    unrelated = graph.invoke({"summary": "strange noise from the roof", "priority": "medium", "faults": [FAN, LEAK],
                              "labour_rate": 40, "max_retries": 2, "passages": passages})["action"]
    assert unrelated["fault_id"] is None and unrelated["guessed"] is False  # no shared word: no guess


def test_the_model_is_shown_the_possible_causes():
    llm = FakeLLM(['{"fault_id": "f1"}'])
    fan = {**FAN, "causes": ["Condenser fan motor has failed"]}
    run("something odd in the plant room", llm=llm, faults=[fan, LEAK])
    assert "Condenser fan motor has failed" in llm.calls[0][1]["content"]
