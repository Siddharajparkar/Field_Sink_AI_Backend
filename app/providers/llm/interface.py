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
        """messages: [{"role": "system"|"user"|"assistant", "content": str}]

        For a picture, `content` is a list of parts: {"type": "text", "text": ...} and
        {"type": "image_url", "image_url": {"url": "data:image/...;base64,..."}} (the shape Azure OpenAI takes)."""
