"""Azure OpenAI adapter for the Embedder port.

Same variables as the LLM adapter, plus AZURE_OPENAI_EMBED_DEPLOYMENT and AZURE_OPENAI_EMBED_DIMENSIONS.
Not tested against a real resource yet; unit tests use a stub client.
"""
import os

from app.providers.llm.azure import make_client

IS_FAKE = False


class AzureEmbedder:
    def __init__(self, client, deployment: str, dimensions: int):
        self.client = client
        self.deployment = deployment
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self.client.embeddings.create(model=self.deployment, input=texts)
        return [item.embedding for item in resp.data]


def create() -> AzureEmbedder:
    deployment = os.environ.get("AZURE_OPENAI_EMBED_DEPLOYMENT")
    dims = os.environ.get("AZURE_OPENAI_EMBED_DIMENSIONS")
    if not deployment or not dims:
        raise RuntimeError("Set AZURE_OPENAI_EMBED_DEPLOYMENT and AZURE_OPENAI_EMBED_DIMENSIONS.")
    return AzureEmbedder(make_client(), deployment, int(dims))
