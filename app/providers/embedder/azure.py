"""Azure OpenAI adapter for the Embedder port (task 166).

Same variables as the LLM adapter, plus AZURE_OPENAI_EMBED_DEPLOYMENT and AZURE_OPENAI_EMBED_DIMENSIONS (must equal the
size of kb.chunks.embedding, 1536 in contract C2). Optional: AZURE_OPENAI_EMBED_SEND_DIMENSIONS=1 asks the model itself
for that size (text-embedding-3 models only; use it with a larger model). Every vector is checked against the size,
so a wrong deployment fails loudly here and never corrupts the index.
"""
import os

from app.providers.llm.azure import make_client

IS_FAKE = False


class AzureEmbedder:
    def __init__(self, client, deployment: str, dimensions: int, send_dimensions: bool = False):
        self.client = client
        self.deployment = deployment
        self.dimensions = dimensions
        self.send_dimensions = send_dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        extra = {"dimensions": self.dimensions} if self.send_dimensions else {}
        resp = self.client.embeddings.create(model=self.deployment, input=texts, **extra)
        vectors = [item.embedding for item in sorted(resp.data, key=lambda d: getattr(d, "index", 0))]
        if len(vectors) != len(texts):
            raise ValueError(f"asked for {len(texts)} embeddings, got {len(vectors)}")
        for vector in vectors:
            if len(vector) != self.dimensions:
                raise ValueError(f"the model returned {len(vector)} numbers, but {self.dimensions} are expected "
                                 "(check AZURE_OPENAI_EMBED_DEPLOYMENT and AZURE_OPENAI_EMBED_DIMENSIONS)")
        return vectors


def create() -> AzureEmbedder:
    deployment = os.environ.get("AZURE_OPENAI_EMBED_DEPLOYMENT")
    dims = os.environ.get("AZURE_OPENAI_EMBED_DIMENSIONS")
    if not deployment or not dims:
        raise RuntimeError("Set AZURE_OPENAI_EMBED_DEPLOYMENT and AZURE_OPENAI_EMBED_DIMENSIONS.")
    return AzureEmbedder(make_client(), deployment, int(dims),
                         send_dimensions=os.environ.get("AZURE_OPENAI_EMBED_SEND_DIMENSIONS") == "1")
