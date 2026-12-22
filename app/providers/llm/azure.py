"""Azure OpenAI / Foundry adapter for the LLM port (task 166).

Environment variables (names only): AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_API_VERSION,
AZURE_OPENAI_CHAT_DEPLOYMENT. Optional: AZURE_OPENAI_TIMEOUT_SECONDS (default 10), AZURE_OPENAI_MAX_RETRIES
(default 1), AZURE_OPENAI_MAX_OUTPUT_TOKENS (a cap on every answer, to keep the cost down; none by default).
Not tested against a real resource in the normal tests; they use a stub client. See tests/smoke for the opt-in check.
"""
import os

from app.core.llm_limits import output_cap
from app.providers.llm.interface import LLMResult

IS_FAKE = False
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_RETRIES = 1


class AzureLLM:
    def __init__(self, client, deployment: str, max_output_tokens: int | None = None):
        self.client = client
        self.deployment = deployment
        self.max_output_tokens = max_output_tokens

    def complete(self, messages: list[dict], *, model: str | None = None) -> LLMResult:
        caps = [c for c in (self.max_output_tokens, output_cap.get()) if c]  # the shorter cap wins
        extra = {"max_completion_tokens": min(caps)} if caps else {}
        resp = self.client.chat.completions.create(model=model or self.deployment, messages=messages, **extra)
        usage = resp.usage
        text = resp.choices[0].message.content if resp.choices else ""
        return LLMResult(text=text or "", tokens_in=getattr(usage, "prompt_tokens", 0),
                         tokens_out=getattr(usage, "completion_tokens", 0))


def _number(name: str, default: float, kind=float):
    raw = os.environ.get(name)
    if not raw:
        return default
    try:
        value = kind(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a number, got {raw!r}") from exc
    if value < 0:
        raise RuntimeError(f"{name} must not be negative")
    return value


def make_client():
    from openai import AzureOpenAI

    needed = ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_API_VERSION")
    missing = [n for n in needed if not os.environ.get(n)]
    if missing:
        raise RuntimeError("Missing environment variables: " + ", ".join(missing))
    return AzureOpenAI(azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"], api_key=os.environ["AZURE_OPENAI_API_KEY"],
                       api_version=os.environ["AZURE_OPENAI_API_VERSION"],
                       timeout=_number("AZURE_OPENAI_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS),
                       max_retries=_number("AZURE_OPENAI_MAX_RETRIES", DEFAULT_MAX_RETRIES, int))


def create() -> AzureLLM:
    deployment = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT")
    if not deployment:
        raise RuntimeError("Set AZURE_OPENAI_CHAT_DEPLOYMENT.")
    cap = _number("AZURE_OPENAI_MAX_OUTPUT_TOKENS", 0, int)
    return AzureLLM(make_client(), deployment, int(cap) or None)
