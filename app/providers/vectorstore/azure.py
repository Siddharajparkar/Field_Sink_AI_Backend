"""Azure AI Search adapter for the vectorstore port, over plain HTTPS (httpx, no extra package).

The default store stays PostgreSQL pgvector (decision D-019): the knowledge base lives with the rest of the data and
needs no extra resource. Choose this adapter to keep the chunks in an Azure AI Search index instead (hybrid search,
scaling out the search). Select it with ADAPTERS__VECTORSTORE=azure. Environment variables (names only):
  AZURE_SEARCH_ENDPOINT   https://<service>.search.windows.net
  AZURE_SEARCH_KEY        an admin key of the search service (writing and reading)
Optional: AZURE_SEARCH_INDEX (default fieldserve-chunks), AZURE_SEARCH_TIMEOUT_SECONDS (default 15).
In Key Vault the key is kept as azure-search-key.

Run `python -m scripts.search_index` once to create the index (or call AzureSearchStore.ensure_index()). The index holds
the chunk id, the text, the 1536-number vector and the fields a search may filter on (doc_id, acl_role, product_id,
doc_type). Re-indexing the documents (the ingestion run) fills it.
"""
import os

import httpx

from app.providers.vectorstore.interface import VectorDoc, VectorHit

IS_FAKE = False
API_VERSION = "2024-07-01"
DIMENSIONS = 1536
DEFAULT_INDEX = "fieldserve-chunks"
DEFAULT_TIMEOUT_SECONDS = 15.0
BATCH = 500
FILTER_FIELDS = ("doc_id", "acl_role", "product_id", "doc_type")
STORED_FIELDS = ("text", "doc_id", "section_ref", "acl_role", "product_id", "doc_type", "title", "content_hash")


def odata_filter(filters: dict | None) -> str | None:
    """`field eq 'value'` joined with and. Only the fields the index can filter on are accepted."""
    clauses = []
    for key, value in (filters or {}).items():
        if key not in FILTER_FIELDS:
            raise ValueError(f"cannot filter on {key}")
        clauses.append(f"{key} eq '{str(value).replace(chr(39), chr(39) * 2)}'")
    return " and ".join(clauses) or None


class AzureSearchStore:
    dimensions = DIMENSIONS

    def __init__(self, client: httpx.Client, endpoint: str, key: str, index: str = DEFAULT_INDEX):
        self.client, self.endpoint, self.key, self.index = client, endpoint.rstrip("/"), key, index

    def _call(self, method: str, path: str, body: dict | None = None) -> dict:
        resp = self.client.request(method, f"{self.endpoint}{path}", params={"api-version": API_VERSION},
                                   headers={"api-key": self.key, "Content-Type": "application/json"}, json=body)
        resp.raise_for_status()
        return resp.json() if resp.content else {}

    def ensure_index(self) -> None:
        """Creates the index when it is not there yet (safe to run again)."""
        schema = {"name": self.index, "fields": [
            {"name": "id", "type": "Edm.String", "key": True, "filterable": True},
            {"name": "text", "type": "Edm.String", "searchable": True},
            {"name": "title", "type": "Edm.String", "searchable": True},
            {"name": "section_ref", "type": "Edm.String", "retrievable": True},
            {"name": "content_hash", "type": "Edm.String", "retrievable": True},
            *({"name": f, "type": "Edm.String", "filterable": True} for f in FILTER_FIELDS),
            {"name": "vector", "type": "Collection(Edm.Single)", "searchable": True, "retrievable": False,
             "dimensions": DIMENSIONS, "vectorSearchProfile": "fieldserve-profile"}],
            "vectorSearch": {"algorithms": [{"name": "fieldserve-hnsw", "kind": "hnsw",
                                             "hnswParameters": {"metric": "cosine"}}],
                             "profiles": [{"name": "fieldserve-profile", "algorithm": "fieldserve-hnsw"}]}}
        self._call("PUT", f"/indexes/{self.index}", schema)

    def upsert(self, docs: list[VectorDoc]) -> None:
        for start in range(0, len(docs), BATCH):
            actions = []
            for d in docs[start:start + BATCH]:
                if len(d.vector) != DIMENSIONS:
                    raise ValueError(f"vector must have {DIMENSIONS} numbers, got {len(d.vector)}")
                actions.append({"@search.action": "mergeOrUpload", "id": d.id, "vector": [float(v) for v in d.vector],
                                **{f: d.fields[f] for f in STORED_FIELDS if d.fields.get(f) is not None}})
            self._call("POST", f"/indexes/{self.index}/docs/index", {"value": actions})

    def _hits(self, body: dict) -> list[VectorHit]:
        return [VectorHit(h["id"], float(h.get("@search.score") or 0), {f: h.get(f) for f in STORED_FIELDS if f in h})
                for h in body.get("value", [])]

    def search(self, vector: list[float], top_k: int = 5, filters: dict | None = None) -> list[VectorHit]:
        if len(vector) != DIMENSIONS:
            raise ValueError(f"vector must have {DIMENSIONS} numbers, got {len(vector)}")
        body = {"top": top_k, "select": ",".join(("id", *STORED_FIELDS)),
                "vectorQueries": [{"kind": "vector", "vector": [float(v) for v in vector], "fields": "vector", "k": top_k}]}
        if flt := odata_filter(filters):
            body["filter"] = flt
        return self._hits(self._call("POST", f"/indexes/{self.index}/docs/search", body))

    def search_keyword(self, query: str, top_k: int = 5, filters: dict | None = None) -> list[VectorHit]:
        body = {"search": query, "searchFields": "text,title", "queryType": "simple", "top": top_k,
                "select": ",".join(("id", *STORED_FIELDS))}
        if flt := odata_filter(filters):
            body["filter"] = flt
        return self._hits(self._call("POST", f"/indexes/{self.index}/docs/search", body))

    def delete(self, ids: list[str]) -> None:
        for start in range(0, len(ids), BATCH):
            self._call("POST", f"/indexes/{self.index}/docs/index",
                       {"value": [{"@search.action": "delete", "id": i} for i in ids[start:start + BATCH]]})


def create() -> AzureSearchStore:
    endpoint, key = os.environ.get("AZURE_SEARCH_ENDPOINT"), os.environ.get("AZURE_SEARCH_KEY")
    if not endpoint or not key:
        raise RuntimeError("Set AZURE_SEARCH_ENDPOINT and AZURE_SEARCH_KEY.")
    timeout = float(os.environ.get("AZURE_SEARCH_TIMEOUT_SECONDS") or DEFAULT_TIMEOUT_SECONDS)
    return AzureSearchStore(httpx.Client(timeout=timeout), endpoint, key, os.environ.get("AZURE_SEARCH_INDEX") or DEFAULT_INDEX)
