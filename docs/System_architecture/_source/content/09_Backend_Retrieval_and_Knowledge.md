# Backend: Retrieval, Fast Path and the Knowledge Base Admin

## 1. What this part is, in simple words
This is the "library and librarian". The **knowledge base** (schema `kb`) stores manuals, safety procedures (SOP), bulletins and learned fixes as small pieces called **chunks**. **Retrieval** (`app/modules/retrieval`) finds the right chunks for a question, only those the asker's role may read. The **fast path** offers a proven earlier fix before the manuals. **kb_admin** lets a lead upload documents and watch their loading.

## 2. Architecture diagram
```mermaid
flowchart TD
  Q["Question from FIXORA, SERVA or MCP knowledge tool"] --> RW["rewrite_query (optional, LLM)"]
  RW --> EM["embedder: question to vector"]
  EM --> SQL["ONE SQL: keyword list (tsv, GIN) + vector list (HNSW, cosine) + access rule"]
  SQL --> RRF["fuse: reciprocal rank fusion, k=60"]
  RRF --> MS["min_score floor on vector-only hits"]
  MS --> BO["recency.boost_hits: recent learned fixes x(1+weight)"]
  BO --> RR["reranker adapter (azure, rules or keep order)"]
  RR --> GD["guard.check_documents: drop passages with hidden orders"]
  GD --> OUT["top_k chunks"]
  OUT --> LG["log_search -> retrieval logs"]
  FP["Fast path: tier1 same model+fault, tier2 vector over proven cases"] --> OUT2["Proven fix answer"]
  BR["breaker.check: switches fast path off if too many fail"] -.-> FP
  UP["Lead uploads file"] --> KA["kb_admin.register_upload"] --> JOB["job ingest_run"] --> ING["ingestion pipeline subprocess"] --> KB[("kb.documents, kb.chunks")]
  KB --> SQL
```

## 3. Sub-modules
| File | Role |
|---|---|
| `retrieval/service.py` | hybrid search, `get_section`, `similar_cases`, `propose_candidate`, `rewrite_query`, `run_search`, `search`, `log_search` |
| `retrieval/cases.py` | advice from resolved cases: `case_advice` (worked, failed, already tried, pitfalls), `recommend`, `seen_before` |
| `retrieval/fastpath/service.py` | `tier1`, `tier2`, `lookup`, `mark_stale`, `shadow` (a silent comparison run), `shadow_report` |
| `retrieval/fastpath/breaker.py` | circuit breaker (task K12) |
| `retrieval/quality.py` | retrieval check: do real questions find the right document (rank, median) |
| `retrieval/answer_quality.py` | answer check: is the answer built from the sources (LLM judge, `evaluate`, `tracked`) |
| `retrieval/router.py` | `GET /kb/documents` (`listKbDocuments`), `GET /kb/sections/{chunk_id}` (`getKbSection`), `GET /kb/retrieval-logs` (`listRetrievalLogs`) |
| `kb_admin/service.py` | upload validation, versions, removal and restore, ingestion run list and retry |
| `kb_admin/ingest.py` | runs the ingestion pipeline for one file; loads fault records at start-up |
| `kb_admin/router.py` | `POST /kb/uploads` (`createKbUpload`), `GET /kb/ingestion-runs`, `POST /kb/ingestion-runs/{run_id}/retry`, `DELETE /kb/documents/{doc_id}` (`removeKbDocument`), `POST /kb/documents/{doc_id}/restore` |

## 4. Step by step: a manual search
1. The caller's rights (`RlsContext`) are fixed. `rewrite_query` may reword the question (prompt `retrieval/query_rewrite.v1.txt`). Codes the person typed are kept.
2. The embedder turns the text into a vector of fixed size (`DIMENSIONS`, must match or `ValueError`).
3. `hybrid_search` runs **one SQL statement** that returns two ranked lists of up to `POOL`=50 each: full text and vector. Only **active** documents and only chunks the role may read (`acl_role`). Row level security repeats this rule.
4. `fuse`: each list gives a chunk `1 / (60 + rank)`; the sums decide order. Ties are broken by chunk id.
5. A chunk found **only** by vector with similarity below `retrieval.min_score` is dropped. A keyword hit is always kept.
6. `recency.boost_hits` lifts recent learned fixes (see Learning PDF). Nothing is removed.
7. If a real reranker is selected (`ADAPTERS__RERANKER`), a wider pool (`max(2×top_k, 10)`, up to 50) is reordered with the question and a product hint.
8. `_without_orders` asks the guard to drop passages that look like hidden instructions.
9. The search is logged (`tier` = `hybrid` or `hybrid+rewrite`, hit count, milliseconds).

## 5. Step by step: the fast path
- **Tier 1** (`fastpath.tier1`): proven cases of the same model and fault code. Ordered by: same asset first, recency rank, symptom word overlap (needs `learning.fastpath_symptom_overlap`), confidence.
- **Tier 2** (`tier2`): vector search over proven cases, cosine at least `learning.fastpath_gate_threshold`.
- Only cases that are active, not stale, not under caution and not failing more than working pass the gate.
- **Breaker**: looks at followed fast-path outcomes of the last `learning.breaker_window_days`. One case failing at `learning.breaker_failure_rate` after 3 tries is put under caution. If too many of all fail (needs `learning.breaker_min_outcomes`) it sets `flags.fastpath_enabled=false` and tells leads. Only a person turns it back on.
- `mark_stale` marks cases whose source document version changed.

## 6. Step by step: uploading a document (`kb_admin`)
1. `POST /kb/uploads` with base64 content. `decode_base64` checks the encoding.
2. `register_upload`: `doc_type` must be a known type; `acl_role` must be allowed (default from constants); title and product required; certificates only with `acl_role=restricted`.
3. `safe_file_name` cleans the name. `check_content`: not empty, at most `kb.max_upload_mb` MB (default 25), a PDF must start with `%PDF-`, a text file must be UTF-8 with no binary bytes.
4. The id is `<doc_type>-<first 12 chars of SHA-256>`: the same file always gets the same id, so a second upload changes nothing.
5. A replacement (`replaces_doc_id`) keeps the id, bumps the version, and only an **active** manual, SOP or bulletin may be replaced.
6. If an `ingest_run` job for this doc is already queued or running, no second job is made.
7. The file is stored in blob storage at `kb/uploads/<doc_id>/...` and an `ingest_run` job is queued. Status shown: pending, running, done, failed.
8. The job handler calls `kb_admin/ingest.ingest`: it finds the ingestion folder (`INGESTION_DIR` or a sibling folder containing `ingest/pipeline.py`), needs `uv` on the PATH, writes the file to a temp folder and runs the pipeline CLI with `DATABASE_URL_INGEST`, `EMBEDDER` (fake or azure) and its own virtual environment `~/.fieldserve/ingestion-venv`. It reads "chunks written N" from the output.
9. **Known mismatch:** the backend runs `fieldserve-ingest add ...`, but the ingestion CLI present in the folder has only `run` and `validate`. See the Edge Cases master file.

## 7. Data
`kb.documents` (doc_id, doc_type, title, product_id, version, status), `kb.chunks` (chunk_id, doc_id, section_ref, chunk_text, tsv, embedding, acl_role, product_id), `app.retrieval_logs`. Statuses include `active`, `pending`, `removed`.

## 8. Configuration
| Setting | Purpose | Default | If wrong |
|---|---|---|---|
| `retrieval.top_k` | chunks returned (FIXORA keeps 4) | 8 | 1 means thin answers |
| `retrieval.min_score` | floor for vector-only hits | 0 | too high hides real hits |
| `kb.max_upload_mb` | upload size limit | 25 | |
| `flags.fastpath_enabled` | proven-fix path on or off | true | off: manuals only |
| `learning.fastpath_gate_threshold` | tier 2 similarity | 0.9 | low gives wrong fixes |
| `learning.fastpath_symptom_overlap` | tier 1 symptom share | 0.2 | |
| `learning.breaker_window_days`, `breaker_failure_rate`, `breaker_min_outcomes` | breaker | 7, 0.5, 6 | |
| `ADAPTERS__EMBEDDER`, `ADAPTERS__RERANKER`, `ADAPTERS__VECTORSTORE` | choose adapters | see Providers PDF | startup guard blocks fakes in production |
| `INGESTION_DIR` | where the ingestion repo is | auto-detect sibling | ingest job fails with a clear message |

## 9. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Restricted manual asked by a normal engineer | not returned, looks like it does not exist | SQL access rule, RLS |
| Vector wrong size | `ValueError` | `hybrid_search` |
| Hidden instructions in a manual | passage dropped | `_without_orders` |
| Same file uploaded twice | same id, nothing changes; no second job | `document_id`, `register_upload` |
| Fake file named .pdf | refused | `check_content` |
| Fast path starts failing | breaker switches it off and tells leads | `breaker.check` |
| Ingestion folder or `uv` missing | `IngestError` with a clear text | `ingest.py` |
| Ingestion CLI has no `add` command | **Not handled** (7 tests fail) | `ingest.add_command` |
