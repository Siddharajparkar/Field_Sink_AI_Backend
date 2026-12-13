"""Fake LLM: deterministic, no network. Pass scripted replies for graph tests."""
from app.providers.llm.interface import LLMResult

IS_FAKE = True


class FakeLLM:
    def __init__(self, replies: list[str] | None = None):
        self.replies = list(replies or [])
        self.calls: list[list[dict]] = []

    def complete(self, messages: list[dict], *, model: str | None = None) -> LLMResult:
        self.calls.append(messages)
        last = next((_text(m["content"]) for m in reversed(messages) if m["role"] == "user"), "")
        text = self.replies.pop(0) if self.replies else f"FAKE-LLM: {last[:200]}"
        return LLMResult(text=text, tokens_in=sum(len(_text(m["content"]).split()) for m in messages),
                         tokens_out=len(text.split()))


def _text(content) -> str:
    """The words of a message; picture parts are ignored."""
    if isinstance(content, str):
        return content
    return " ".join(part.get("text", "") for part in content if part.get("type") == "text")


def create() -> FakeLLM:
    return FakeLLM()
