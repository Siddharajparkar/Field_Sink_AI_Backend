"""The Triage graph with the Fake model: diagnosis, estimate arithmetic and when it gives up."""
from app.modules.agents import registry
from app.modules.agents.graphs.triage.graph import check_estimate, work_out
from app.providers.llm.fake import FakeLLM

FAN = {"fault_id": "f1", "code": "E101", "title": "Unit not cooling", "severity": "high", "hours": [1, 3],
       "parts": [{"part_no": "FAN-1", "name": "Fan", "qty": 2, "unit_cost": 120.5}]}
LEAK = {"fault_id": "f2", "code": "E300", "title": "Water leaking", "severity": "low", "hours": [1], "parts": []}


def run(summary, llm=None, rate=40, faults=(FAN, LEAK), priority="medium"):
    graph = registry.get_graph("triage", llm=llm or FakeLLM())
    return graph.invoke({"summary": summary, "priority": priority, "faults": list(faults), "labour_rate": rate,
                         "max_retries": 2})["action"]


def test_the_estimate_is_hours_times_rate_plus_parts():
    action = run("The chiller is not cooling")
    assert action == {"type": "route", "fault_id": "f1", "priority": "high", "est_cost": 321.0, "est_hours": 2.0}


def test_the_fault_code_in_the_text_wins():
    assert run("Panel shows E300, not cooling")["fault_id"] == "f2"


def test_the_model_may_choose_only_a_known_fault():
    llm = FakeLLM(['{"fault_id": "made-up"}', '{"fault_id": "f2"}'])
    assert run("something odd in the plant room", llm=llm)["fault_id"] == "f2"
    assert len(llm.calls) == 2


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
    estimate, _ = work_out(FAN, 40)
    assert check_estimate(estimate, FAN, 40) is None
    assert "add up" in check_estimate({**estimate, "total": 1.0}, FAN, 40)
    assert "parts differ" in check_estimate({**estimate, "parts": []}, FAN, 40)
