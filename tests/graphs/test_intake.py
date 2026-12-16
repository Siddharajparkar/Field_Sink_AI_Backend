"""The Intake graph with the Fake model: what it asks, when it acts, and what it never does."""
from app.modules.agents import registry
from app.modules.agents.graphs.intake import rules
from app.providers.llm.fake import FakeLLM

ASSETS = [{"asset_id": "a1", "serial_no": "SN-1", "qr_code": None, "model_name": "Chiller X"},
          {"asset_id": "a2", "serial_no": "SN-2", "qr_code": None, "model_name": "Boiler Y"}]


def asked(reply):
    return any(question in reply for _, _, question, _ in rules.QUESTIONS)


def talk(*messages, assets=ASSETS, tickets=(), thread_ticket_id=None, llm=None, skip=True):
    """Customer messages in turn; returns the state after the last one. Follow-up questions are skipped."""
    graph, history = registry.get_graph("intake", llm=llm or FakeLLM()), []
    for message in messages:
        history.append({"role": "user", "text": message})
        state = graph.invoke({"messages": history, "assets": assets, "tickets": list(tickets),
                              "thread_ticket_id": thread_ticket_id})
        history.append({"role": "assistant", "text": state["output"]})
        while skip and asked(state["output"]):
            history.append({"role": "user", "text": "skip"})
            state = graph.invoke({"messages": history, "assets": assets, "tickets": list(tickets),
                                  "thread_ticket_id": thread_ticket_id})
            history.append({"role": "assistant", "text": state["output"]})
    return state


def test_it_asks_for_what_is_missing_then_confirms_before_acting():
    assert "What is wrong" in talk("hello")["output"]
    which = talk("The unit is not cooling at all")
    assert "Which equipment" in which["output"] and which["action"] is None
    confirm = talk("The unit is not cooling at all", "1")
    assert "Please confirm" in confirm["output"] and "SN-1" in confirm["output"] and confirm["action"] is None
    done = talk("The unit is not cooling at all", "1", "yes")
    assert done["action"] == {"type": "create_ticket", "asset_id": "a1", "priority": "high",
                              "summary": "The unit is not cooling at all", "description": ""}


def test_one_message_with_everything_goes_straight_to_confirmation():
    state = talk("Boiler Y is making a strange noise since morning")
    assert "SN-2" in state["output"] and "Priority: low" in state["output"]


def test_yes_without_a_confirmation_question_creates_nothing():
    assert talk("yes")["action"] is None


def test_no_starts_again():
    state = talk("SN-1 is not cooling", "no", "SN-2 is leaking water badly", "yes")
    assert state["action"]["asset_id"] == "a2" and "cooling" not in state["action"]["summary"]


def test_danger_gets_the_safety_note_and_critical_priority():
    state = talk("SN-1 has a gas smell and smoke")
    assert state["output"].startswith("Safety first") and "Priority: critical" in state["output"]


def test_an_open_ticket_for_the_same_equipment_is_not_duplicated():
    open_ticket = {"ticket_id": "t-9", "status": "assigned", "asset_id": "a1", "summary": "no cooling"}
    state = talk("SN-1 is not cooling", tickets=[open_ticket])
    assert state["action"] == {"type": "link_ticket", "ticket_id": "t-9"} and "t-9" in state["output"]
    assert "t-9" in talk("what is the status of my ticket?", tickets=[open_ticket])["output"]


def test_a_model_may_raise_the_priority_but_never_lower_it():
    low = '{"problem": "Unit is off", "severity": "low"}'
    assert "Priority: high" in talk("SN-1 has stopped completely", llm=FakeLLM([low] * 9))["output"]
    critical = '{"problem": "Unit is off", "severity": "critical"}'
    assert "Priority: critical" in talk("SN-1 has stopped completely", llm=FakeLLM([critical] * 9))["output"]


def test_a_customer_with_no_equipment_is_sent_to_the_desk():
    assert "service desk" in talk("it is not cooling", assets=[])["output"]


def test_it_asks_about_the_product_problem_before_confirming():
    first = "SN-1 is not cooling"  # the working state is already told, so it is not asked again
    said, asked_in_turn = [first], []
    for answer in ("Warm air since Monday", "E12", "no", "there was a power cut"):
        asked_in_turn.append(talk(*said, skip=False)["output"])
        said.append(answer)
    expected = ["description", "error_code", "safety", "before"]
    assert [next(k for k, _, q, _ in rules.QUESTIONS if q in reply) for reply in asked_in_turn] == expected
    confirm = talk(*said, skip=False)["output"]
    for part in ("What happens: Warm air since Monday", "Error code: E12", "Before it started: there was a power cut"):
        assert part in confirm
    done = talk(*said, "yes", skip=False)["action"]
    assert done["summary"] == first and "Warm air since Monday" in done["description"]


def test_a_yes_to_the_safety_question_makes_it_critical_and_no_smoke_does_not():
    base = ("SN-1 is not cooling", "It runs warm", "no")
    assert "Priority: critical" in talk(*base, "yes, there is smoke", "nothing", skip=False)["output"]
    calm = talk(*base, "no smoke at all", "nothing", skip=False)["output"]
    assert "Priority: high" in calm and not calm.startswith("Safety first")
