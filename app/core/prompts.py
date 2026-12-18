"""Where every prompt is read from (task 692).

`load("triage/diagnose.md")` returns prompts/triage/diagnose.md. To try another wording without touching code, put the
new file next to it and name it in config: prompts.files = {"triage/diagnose.md": "triage/diagnose.v2.md"}.
"""
from pathlib import Path

from app.core.deps import get_config_service

DIR = Path(__file__).resolve().parents[2] / "prompts"


def load(name: str) -> str:
    chosen = (get_config_service().get("prompts.files") or {}).get(name, name)
    path = (DIR / chosen).resolve()
    if not path.is_relative_to(DIR):
        raise ValueError(f"prompt {chosen} is outside the prompts folder")
    return path.read_text(encoding="utf-8").strip()
