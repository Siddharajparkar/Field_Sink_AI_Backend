"""LLM port: one call, text in, text out."""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class LLMResult:
    text: str
    tokens_in: int = 0
    tokens_out: int = 0


class LLMPort(Protocol):
    def complete(self, messages: list[dict], *, model: str | None = None) -> LLMResult:
        """messages: [{"role": "system"|"user"|"assistant", "content": str}]"""
