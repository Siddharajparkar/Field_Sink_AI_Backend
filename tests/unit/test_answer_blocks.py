from app.modules.agents.blocks import build

TEXT = """Check the supply first.
1. Switch the unit off.
2. Measure 24 V at J4.
WARNING: lock out the supply before opening the cabinet.
- Multimeter
- Torx key"""


def test_an_answer_becomes_steps_a_warning_bullets_sources_and_follow_ups():
    cites = [{"doc_id": "D1", "title": "Service manual", "section_ref": "14.1"}]
    parts = build(TEXT, cites, False, ["Which parts do I need?"])
    assert [p["type"] for p in parts] == ["text", "steps", "warning", "bullets", "sources", "follow_ups"]
    assert parts[1]["items"] == ["Switch the unit off.", "Measure 24 V at J4."]
    assert parts[2]["text"].startswith("lock out the supply")
    assert parts[4]["items"][0]["section_ref"] == "14.1" and parts[5]["items"] == ["Which parts do I need?"]


def test_nothing_is_added_that_the_answer_did_not_say():
    assert build("Just a sentence.", [], False, []) == [{"type": "text", "text": "Just a sentence."}]
    assert build("", [], False, []) == []


def test_an_official_safety_procedure_is_marked_as_a_warning():
    assert build("Isolate the supply.", [], True, [])[0]["type"] == "warning"
