"""No code path lets a model change a status, publish or change a setting (K12, plan task 704).

A function that asks a model (it calls `.complete(`) must not also make those changes. Status changes, publishing
and settings happen in other functions, after a person's decision or by a fixed rule (such as the failure counts).
"""
import ast
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "app"
CHANGES = {
    "changes a setting": r"config\.set\(|\.set\(\s*\"flags\.",
    "changes a learned status": r"set_status\(|UPDATE app\.(resolved_cases|lessons) SET status",
    "publishes": r"publish_case\(|publish_lesson\(|\.upsert\(",
    "approves": r"gates\.decide\(|decide_lesson\(",
}


def functions_that_ask_a_model():
    for path in APP.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        if ".complete(" not in source:
            continue
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                body = ast.get_source_segment(source, node) or ""
                if ".complete(" in body:
                    yield path, node.name, body


def test_code_that_asks_a_model_never_decides():
    asking = list(functions_that_ask_a_model())
    assert len(asking) >= 3, "expected the intake, copilot and lesson code to ask a model"
    found = [f"{path.relative_to(APP)}:{name} {what}" for path, name, body in asking
             for what, rule in CHANGES.items() if re.search(rule, body)]
    assert found == []
