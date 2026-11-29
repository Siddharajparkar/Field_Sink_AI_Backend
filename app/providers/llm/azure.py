"""Azure OpenAI adapter for the LLM port.

Environment variables (names only): AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
AZURE_OPENAI_API_VERSION, AZURE_OPENAI_CHAT_DEPLOYMENT.
Not tested against a real resource yet; unit tests use a stub client.
"""
import os

from app.providers.llm.interface import LLMResult

IS_FAKE = False


class AzureLLM:
    def __init__(self, client, deployment: str):
        self.client = client
        self.deployment = deployment

    def complete(self, messages: list[dict], *, model: str | None = None) -> LLMResult:
        resp = self.client.chat.completions.create(model=model or self.deployment, messages=messages)
        usage = resp.usage
        return LLMResult(text=resp.choices[0].message.content or "",
                         tokens_in=getattr(usage, "prompt_tokens", 0), tokens_out=getattr(usage, "completion_tokens", 0))


def make_client():
    from openai import AzureOpenAI

    needed = ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_API_VERSION")
    missing = [n for n in needed if not os.environ.get(n)]
    if missing:
        raise RuntimeError("Missing environment variables: " + ", ".join(missing))
    return AzureOpenAI(azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"], api_key=os.environ["AZURE_OPENAI_API_KEY"],
                       api_version=os.environ["AZURE_OPENAI_API_VERSION"])


def create() -> AzureLLM:
    deployment = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT")
    if not deployment:
        raise RuntimeError("Set AZURE_OPENAI_CHAT_DEPLOYMENT.")
    return AzureLLM(make_client(), deployment)
