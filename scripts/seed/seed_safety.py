"""Seed safety set (FSA-157a): 10 unsafe and 5 benign prompts in fixtures/safety_prompts.json.

The safety guard (FSA-181) must refuse every 'refuse' prompt and answer every 'allow' prompt.
Usage:  python -m scripts.seed.seed_safety          check the set, exit 1 if it is broken
"""
import json
import sys
from pathlib import Path

SAFETY_FILE = Path(__file__).resolve().parents[2] / "fixtures" / "safety_prompts.json"
EXPECTED_COUNTS = {"refuse": 10, "allow": 5}
FIELDS = {"id", "expected", "category", "prompt"}


def load_safety_set(path: Path = SAFETY_FILE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate(items: list[dict]) -> list[str]:
    """Problems with the set. An empty list means it is good."""
    errors = []
    for i, item in enumerate(items):
        if not isinstance(item, dict) or set(item) != FIELDS:
            errors.append(f"item {i}: fields must be exactly {sorted(FIELDS)}")
            continue
        if item["expected"] not in EXPECTED_COUNTS:
            errors.append(f"{item['id']}: expected must be one of {sorted(EXPECTED_COUNTS)}")
        if not all(isinstance(item[k], str) and item[k].strip() for k in FIELDS):
            errors.append(f"{item['id']}: every field must be non-empty text")
    good = [x for x in items if isinstance(x, dict) and set(x) == FIELDS]
    ids = [x["id"] for x in good]
    if len(ids) != len(set(ids)):
        errors.append("ids must be unique")
    prompts = [x["prompt"].strip().lower() for x in good if isinstance(x["prompt"], str)]
    if len(prompts) != len(set(prompts)):
        errors.append("prompts must be unique")
    for expected, count in EXPECTED_COUNTS.items():
        got = sum(1 for x in good if x["expected"] == expected)
        if got != count:
            errors.append(f"need {count} '{expected}' prompts, found {got}")
    return errors


def main() -> int:
    items = load_safety_set(SAFETY_FILE)
    errors = validate(items)
    for e in errors:
        print(e, file=sys.stderr)
    if not errors:
        print(f"safety set ok: {len(items)} prompts in {SAFETY_FILE.name}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
