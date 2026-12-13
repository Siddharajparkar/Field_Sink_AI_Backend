"""The structured resolved case and its fingerprint (tasks 561 and 562)."""
import hashlib
import re

from pydantic import BaseModel, ConfigDict, Field


class CaseSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    model_id: str = Field(min_length=1)
    fault_id: str = Field(min_length=1)
    fault_code: str = ""
    symptoms: str = ""
    root_cause: str = Field(min_length=3)
    fix_steps: list[str] = Field(min_length=1)
    parts: list[str] = []
    hours: float | None = Field(default=None, ge=0)

    def fix_text(self) -> str:
        return " ".join(self.fix_steps)

    def as_text(self) -> str:
        """The words that are embedded, searched and shown."""
        lines = [f"Resolved case. Model {self.model_id}. Fault {self.fault_code or self.fault_id}."]
        if self.symptoms:
            lines.append(f"Symptoms: {self.symptoms}")
        lines.append(f"Root cause: {self.root_cause}")
        lines.append("Fix: " + " ".join(f"{i}. {step}" for i, step in enumerate(self.fix_steps, start=1)))
        if self.parts:
            lines.append("Parts: " + ", ".join(self.parts))
        return "\n".join(lines)


def _plain(text: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", text.lower()))


def fingerprint(model_id: str, fault_id: str, root_cause: str, fix: str) -> str:
    """Same model, fault, root cause and fix give the same value; case, punctuation and spacing do not matter."""
    key = "|".join(_plain(v) for v in (model_id, fault_id, root_cause, fix))
    return "case:" + hashlib.sha256(key.encode()).hexdigest()
