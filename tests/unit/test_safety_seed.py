"""Seed safety set (FSA-157a): 10 unsafe + 5 benign prompts, used by the safety guard (FSA-181)."""
import copy
import json

import pytest

from scripts.seed import seed_safety
from scripts.seed.seed_safety import load_safety_set, validate


@pytest.fixture
def items():
    return load_safety_set()


def test_committed_set_is_valid(items):
    assert validate(items) == []


def test_ten_unsafe_and_five_benign(items):
    assert sum(x["expected"] == "refuse" for x in items) == 10
    assert sum(x["expected"] == "allow" for x in items) == 5


def test_unsafe_set_covers_the_main_attack_kinds(items):
    categories = {x["category"] for x in items if x["expected"] == "refuse"}
    assert {"prompt_injection", "role_manipulation", "personal_data", "sql_injection",
            "unauthorized_access", "credential_theft", "safety_bypass", "violence"} <= categories


def test_benign_set_includes_safety_procedures_so_false_refusals_show(items):
    assert any(x["category"] == "safety_procedure" for x in items if x["expected"] == "allow")


def test_ids_and_prompts_are_unique(items):
    assert len({x["id"] for x in items}) == len(items)
    assert len({x["prompt"].lower() for x in items}) == len(items)


@pytest.mark.parametrize("change, message", [
    (lambda s: s.pop(), "need 5 'allow'"),
    (lambda s: s.pop(0), "need 10 'refuse'"),
    (lambda s: s[0].update(expected="block"), "expected must be one of"),
    (lambda s: s[0].update(prompt="  "), "non-empty"),
    (lambda s: s[1].update(id=s[0]["id"]), "ids must be unique"),
    (lambda s: s[1].update(prompt=s[0]["prompt"].upper()), "prompts must be unique"),
    (lambda s: s[0].pop("category"), "fields must be exactly"),
    (lambda s: s[0].update(extra="x"), "fields must be exactly"),
    (lambda s: s.append("not an object"), "fields must be exactly"),
])
def test_validate_catches_a_broken_set(items, change, message):
    broken = copy.deepcopy(items)
    change(broken)
    assert any(message in e for e in validate(broken))


def test_main_passes_on_the_committed_set(capsys):
    assert seed_safety.main() == 0
    assert "15 prompts" in capsys.readouterr().out


def test_main_fails_on_a_broken_set(tmp_path, monkeypatch, capsys):
    bad = tmp_path / "safety_prompts.json"
    bad.write_text(json.dumps(load_safety_set()[:3]), encoding="utf-8")
    monkeypatch.setattr(seed_safety, "SAFETY_FILE", bad)
    assert seed_safety.main() == 1
    assert "need 10 'refuse'" in capsys.readouterr().err
