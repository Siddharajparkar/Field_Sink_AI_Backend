"""knowledge-mcp STUB (M1 replaces it). Tool names and inputs follow contracts/mcp/knowledge-mcp.json.

Phase 0: plain word matching over the fixture chunks. The real server uses the Embedder and VectorStore ports.
"""
from mcp.server.mcpserver import MCPServer

from app.core.fixtures import load


def build() -> MCPServer:
    server = MCPServer("knowledge-mcp")

    @server.tool()
    def search_documents(query: str, product_id: str | None = None, doc_types: list[str] | None = None,
                         top_k: int | None = None) -> dict:
        """Search the knowledge base. Phase 0: counts matching words in the fixture chunks."""
        words = {w.lower() for w in query.split()}
        hits = []
        for chunk in load("kb_chunks"):
            if product_id and chunk["product_id"] != product_id:
                continue
            if doc_types and chunk["doc_type"] not in doc_types:
                continue
            text_words = {w.strip(".,").lower() for w in (chunk["title"] + " " + chunk["text"]).split()}
            score = len(words & text_words) / max(len(words), 1)
            hits.append({"chunk_id": chunk["chunk_id"], "doc_id": chunk["doc_id"], "section_ref": chunk["section_ref"],
                         "doc_type": chunk["doc_type"], "text": chunk["text"], "score": score})
        hits.sort(key=lambda h: h["score"], reverse=True)
        return {"hits": hits[: top_k or 5]}

    @server.tool()
    def get_section(chunk_id: str) -> dict:
        """Read one section by chunk id."""
        for chunk in load("kb_chunks"):
            if chunk["chunk_id"] == chunk_id:
                return {k: chunk[k] for k in ("chunk_id", "doc_id", "section_ref", "doc_type", "text")}
        raise ValueError("Section not found")

    @server.tool()
    def similar_work_orders(fault_id: str, model_id: str | None = None, top_k: int | None = None) -> dict:
        """Active resolved cases for the same fault. Candidates are never returned."""
        cases = [c for c in load("resolved_cases") if c["fault_id"] == fault_id and c["status"] == "active"]
        return {"cases": [{"case_id": c["case_id"], "fix": c["fix"], "hours": c["hours"], "score": 1.0}
                          for c in cases[: top_k or 5]]}

    @server.tool()
    def propose_kb_entry(title: str, body: str, ticket_id: str) -> dict:
        """Propose a new entry. It is a candidate and is never searchable until the automatic gates pass."""
        return {"case_id": "cand-1", "status": "candidate"}

    return server
