"""Turns one uploaded text document into searchable passages (job ingest_run). Uses the `ingest` database login,
the only one that may write kb. PDF needs the ingestion pipeline repository; here it is refused with a clear reason."""
import hashlib
import html
import re

from sqlalchemy import create_engine, text

from app.providers.vectorstore.interface import VectorDoc
from app.providers.vectorstore.pgvector import PgVectorStore

MAX_CHARS, OVERLAP = 1200, 200


def sections(body: str) -> list[tuple[str, str]]:
    """(section reference, text). Split at headings; a long section is cut at sentence ends and overlapped, and every
    piece keeps its heading so it can be understood alone."""
    out: list[tuple[str, str]] = []
    parts = re.split(r"(?m)^(#{1,6}\s+.+)$", body)
    blocks = [("", parts[0]), *zip(parts[1::2], parts[2::2], strict=True)]
    for number, (heading, content) in enumerate(blocks):
        title = heading.lstrip("# ").strip()
        content = content.strip()
        piece = 0
        while content:
            cut = len(content)
            if cut > MAX_CHARS:
                cut = max(content.rfind(". ", 0, MAX_CHARS), content.rfind("\n", 0, MAX_CHARS)) + 1
                cut = cut if cut > MAX_CHARS // 2 else MAX_CHARS
            ref = title or f"part-{number + 1}"
            out.append((ref if piece == 0 else f"{ref} ({piece + 1})", f"{title}\n{content[:cut]}".strip()))
            content = content[max(cut - OVERLAP, 1):].strip() if cut < len(content) else ""
            piece += 1
    return out


def plain_text(file_name: str, data: bytes) -> str:
    if file_name.lower().endswith(".pdf"):
        raise ValueError("PDF files are loaded by the ingestion pipeline, not by this upload. Use .md, .txt or .html")
    body = data.decode("utf-8")
    if file_name.lower().endswith(".html"):
        body = re.sub(r"(?is)<(script|style).*?</\1>", " ", body)
        body = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)<h[1-6][^>]*>", "\n## ", body)))
    return body


def ingest(ingest_url: str, blob, embedder, job: dict) -> int:
    """Returns the number of passages written. Running it again for the same file changes nothing."""
    pieces = sections(plain_text(job["file_name"], blob.get(job["blob_path"])))
    if not pieces:
        raise ValueError("The document has no text")
    vectors = embedder.embed([body for _, body in pieces])  # before any write
    engine = create_engine(ingest_url)
    try:
        with engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO kb.documents (doc_id, doc_type, title, product_id, version, content_hash, blob_path, "
                "acl_role, status) VALUES (:d, :ty, :ti, :p, :v, :h, :b, :a, 'active') ON CONFLICT (doc_id) "
                "DO UPDATE SET title = EXCLUDED.title, acl_role = EXCLUDED.acl_role, status = 'active'"),
                {"d": job["doc_id"], "ty": job["doc_type"], "ti": job["title"], "p": job["product_id"],
                 "v": job["version"], "h": job["content_hash"], "b": job["blob_path"], "a": job["acl_role"]})
        PgVectorStore(engine).upsert([
            VectorDoc(f"{job['doc_id']}:{i}", vector, {
                "text": body, "doc_id": job["doc_id"], "section_ref": ref,
                "content_hash": hashlib.sha256(body.encode()).hexdigest(), "acl_role": job["acl_role"],
                "product_id": job["product_id"]})
            for i, ((ref, body), vector) in enumerate(zip(pieces, vectors, strict=True))])
    finally:
        engine.dispose()
    return len(pieces)
