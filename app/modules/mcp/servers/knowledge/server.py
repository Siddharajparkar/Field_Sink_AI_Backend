"""knowledge-mcp server (task 393, M1). Tool names and inputs follow contracts/mcp/knowledge-mcp.json.

With a database (DATABASE_URL) the tools use the retrieval module: hybrid search, section reads, similar cases.
Every tool acts for the caller set in `app.modules.mcp.acting_as` (the MCP client sets it, task 391); with none set
it acts as `anonymous`, which reads public knowledge only. Without a database (dev and tests) the tools read the
fixture chunks with the same access rule. Agents never write SQL: they call these tools.
"""
from mcp.server.mcpserver import MCPServer

from app.core.deps import get_config_service, get_engine
from app.core.fixtures import load
from app.modules.mcp.acting_as import current
from app.modules.retrieval import service
from app.providers import registry


def _hit(chunk: service.Chunk) -> dict:
    return {"chunk_id": chunk.chunk_id, "doc_id": chunk.doc_id, "section_ref": chunk.section_ref or "",
            "doc_type": chunk.doc_type or "", "text": chunk.text, "score": chunk.score}


def build() -> MCPServer:
    server = MCPServer("knowledge-mcp")

    @server.tool()
    def search_documents(query: str, product_id: str | None = None, doc_types: list[str] | None = None,
                         top_k: int | None = None) -> dict:
        """Hybrid search over the knowledge base. Only active documents the caller's role may read."""
        ctx, engine = current(), get_engine()
        if engine is None:  # dev mode: plain word matching over the fixture chunks
            words = {w.lower() for w in query.split()}
            hits = []
            for chunk in load("kb_chunks"):
                if not service.role_may_read(ctx.role, chunk.get("acl_role")):
                    continue
                if (product_id and chunk["product_id"] != product_id) or (doc_types and chunk["doc_type"] not in doc_types):
                    continue
                text_words = {w.strip(".,").lower() for w in (chunk["title"] + " " + chunk["text"]).split()}
                score = len(words & text_words) / max(len(words), 1)
                hits.append({"chunk_id": chunk["chunk_id"], "doc_id": chunk["doc_id"], "section_ref": chunk["section_ref"],
                             "doc_type": chunk["doc_type"], "text": chunk["text"], "score": score})
            hits.sort(key=lambda h: h["score"], reverse=True)
            return {"hits": hits[: top_k or 5]}
        found = service.search(engine, ctx, query, registry.get_adapter("embedder"), top_k=top_k,
                               product_id=product_id, doc_types=doc_types, config=get_config_service())
        return {"hits": [_hit(c) for c in found]}

    @server.tool()
    def get_section(chunk_id: str) -> dict:
        """Read one section by chunk id. A section the caller may not read looks the same as one that does not exist."""
        ctx, engine = current(), get_engine()
        if engine is None:
            for chunk in load("kb_chunks"):
                if chunk["chunk_id"] == chunk_id and service.role_may_read(ctx.role, chunk.get("acl_role")):
                    return {k: chunk[k] for k in ("chunk_id", "doc_id", "section_ref", "doc_type", "text")}
            raise ValueError("Section not found")
        found = service.get_section(engine, ctx, chunk_id)
        if found is None:
            raise ValueError("Section not found")
        return {k: v for k, v in _hit(found).items() if k != "score"}

    @server.tool()
    def similar_work_orders(fault_id: str, model_id: str | None = None, top_k: int | None = None) -> dict:
        """Closed work orders and active resolved cases for a fault. Candidates are never returned."""
        ctx, engine = current(), get_engine()
        if engine is None:
            cases = [c for c in load("resolved_cases") if c["fault_id"] == fault_id and c["status"] == "active"]
            return {"cases": [{"case_id": c["case_id"], "fix": c["fix"], "hours": c["hours"], "score": 1.0}
                              for c in cases[: top_k or 5]]}
        k = top_k or int(get_config_service().get("retrieval.top_k"))
        return {"cases": [{k_: c[k_] for k_ in ("case_id", "fix", "hours", "score")}
                          for c in service.similar_cases(engine, ctx, fault_id, model_id, k)]}

    @server.tool()
    def propose_kb_entry(title: str, body: str, ticket_id: str) -> dict:
        """Propose a new entry. It is a candidate and is never searchable until the automatic gates pass."""
        ctx, engine = current(), get_engine()
        if ctx.role == "anonymous":
            raise ValueError("Proposing an entry needs a signed-in caller")
        if engine is None:
            return {"case_id": "cand-1", "status": "candidate"}
        return service.propose_candidate(engine, ctx, title, body, ticket_id)

    return server
