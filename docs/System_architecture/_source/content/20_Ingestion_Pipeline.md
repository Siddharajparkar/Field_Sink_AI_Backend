# Ingestion Pipeline (the third repository)

## 1. What this part is, in simple words
`2_ingestion_Feild_Sink_AI_Ingestion-pipeline` is a small Python command-line tool (`fieldserve-ingest`). It reads the PDF manuals, safety procedures and bulletins from the **corpus** folder, cuts them into pieces called chunks, turns each chunk into a vector (1536 numbers that stand for its meaning), and writes them to PostgreSQL schema `kb`. The backend then searches those chunks. It is run by hand or by the backend as a subprocess; it is not a deployed service. Python 3.11 or newer (`.python-version` says 3.11), packages `pdfplumber 0.11.11`, `psycopg[binary] 3.3.9`, `openai 3.60.0`.

## 2. Architecture diagram
```mermaid
flowchart TD
  CORP["corpus folder: PDFs + knowledge_base_metadata.json"] --> LD["loaders/metadata.py: manifest checks"]
  LD --> PA["parsers/pdf.py: PDF to sections"]
  PA --> CH["chunking: about 400 tokens, 15 percent overlap"]
  CH --> TG["tagging: access, product, canary tokens"]
  TG --> EM["embedding: batches of 16, retry"]
  EM -->|"Embedder port: azure or fake"| ST["providers/pgvector.py: replace_document"]
  ST --> KB[("kb.documents, kb.chunks, kb.ingestion_runs, kb.ingestion_errors")]
  KB --> BE["Backend hybrid search"]
  BK["Backend: python -m app or lead upload"] -->|"subprocess: uv run fieldserve-ingest ..."| CLI["ingest/cli.py"]
```
Pipeline order stated in the code: **load, parse, chunk, tag, embed, upsert, register, report**.

## 3. Modules (files read)
| File | Role |
|---|---|
| `ingest/cli.py` (105 lines) | commands `run` (`--doc <id>`, `--dry-run`, `--corpus <folder>`) and `validate`; exit codes 0 all good, 1 some documents failed, 2 wrong settings (nothing written) |
| `ingest/config.py` | `load_settings`: `EMBEDDER` (`fake` or `azure`), `CORPUS_DIR`, `DATABASE_URL_INGEST`; reads `.env` then the real environment; `Config` constants: chunk size 400 tokens, overlap 0.15, embed batch 16 |
| `ingest/models.py` | `DocumentEntry`, `Chunk` (`chunk_id` = `doc:section:n`), `Section`, `RunReport` |
| `ingest/loaders/metadata.py` | reads the manifest `knowledge_base_metadata.json` |
| `ingest/parsers/pdf.py` (227 lines) | pdfplumber based: headings (`Chapter N`, `N.N`, SOP `N. TITLE`), tables as rows, warning lines (`WARNING`, `DANGER`, `CAUTION`), drops repeated headers and footers, ignores rotated letters (the big RESTRICTED watermark), skips Contents dot leaders |
| `ingest/chunking/__init__.py` (172 lines) | chunks never cross a section; a fault record (`Error X — ...`), steps, tables (with the table head repeated) and warnings are kept together; 4 characters per token estimate |
| `ingest/tagging/__init__.py` | access roles `engineer` or `restricted` (customers read no documents, D-089); restricted chunks get a canary token `FSA-CANARY-<ROLE>-<hash>` (same token every run) |
| `ingest/embedding/__init__.py` | `embed_all`: batches of 16, up to 5 tries with growing waits |
| `ingest/providers/interface.py` | ports `Embedder` and `KnowledgeStore`; `DIMENSIONS = 1536`; chunk id pattern `^[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+:[0-9]+$`; `check_document` stops bad input before anything is written |
| `ingest/providers/azure.py` | Azure OpenAI embedder: timeout 30 s; transient errors (connection, rate limit, server) are retried; the deployment must be the one the backend searches with |
| `ingest/providers/fake.py` | `FakeEmbedder` (same text, same vector, matches the backend's fake) and `FakeStore` for tests and dry runs |
| `ingest/providers/pgvector.py` | `PgVectorStore`: `document_hash`, `replace_document` (a document is replaced in one step, all or nothing), `deactivate`, `start_run`, `finish_run`, `log_error`, `check` (tables fit contract C2); refuses a fake embedder with a database that is not on this computer (`LOCAL_HOSTS`) |
| `ingest/pipeline.py`, `store/`, `reports/` | **one line each in this folder** (see section 7) |
| `contracts/kb_tables.sql`, `kb_chunks.md`, `VERSION` | pinned copy of the kb tables (contract C2 2.0.0) used by tests only; the backend migrations create the real tables |
| `tests/` | `test_chunking`, `test_cli`, `test_embedding`, `test_loader`, `test_parser`, `test_real_corpus`, `test_store`, `test_tagging`, `smoke/` |
| `ingestion_plan/` | 00 to 15 numbered plan and design notes (guide, architecture, spec, test plan, setup, duplicate rule, hardening, hosted ingestion, work log) |

## 4. The corpus folder and the manifest
The folder holds the PDFs and **`knowledge_base_metadata.json`** (the manifest). At the repo root `corpus/` there are 24 PDFs (8 products x manual, SOP, bulletin) plus the manifest. Keys of the manifest: `knowledge_base`, `generated`, `notes`, `summary`, `products`, `documents`. Each entry of `documents` needs: `doc_id`, `filename`, `document_type` (`Service Manual`, `SOP` or `Service Bulletin`), `title`, `product_id`, `access_level` (`public` or `restricted`) and `revision` or `date`. Example entry (shape only): `doc_id: SD-SM-60402ISHR-EN`, `filename: Smiths_Detection_HI-SCAN_6040-2is_HR_Service_Manual.pdf`, `access_level: public`, `required_certification: null`.
**Mapping:** `Service Manual` to `manual`, `SOP` to `sop`, `Service Bulletin` to `bulletin`; access `public` becomes role `engineer`; `restricted` stays `restricted` (the backend checks the certificate).
**Checks before any write** (`ManifestError`): file listed but missing, file without entry, repeated `doc_id` or file name, missing field, unknown type or access label, `doc_id` with characters outside letters digits `_ . -`, file name with a folder part. A SHA-256 of each file is stored as the document hash, so an unchanged file is skipped.

## 5. Step by step: a run
1. `validate` reads settings and, with a corpus, the manifest; with `DATABASE_URL_INGEST` it checks the tables fit contract C2.
2. `run` loads the documents; each document goes through parse, chunk, tag, embed, write. A failing document is reported and the others go on; nothing of a failed document is written.
3. A report lists loaded, skipped, failed, chunks written and deleted, orphans, and sections with no text.
4. `--dry-run` parses, chunks and tags everything, prints sections and chunks per document and an estimated token total, calls nothing paid and writes nothing.

## 6. Configuration (names only; `.env.example` holds placeholders)
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| `CORPUS_DIR` | folder with PDFs and manifest | none | "give --corpus <folder> or set CORPUS_DIR" |
| `DATABASE_URL_INGEST` | connection of the `ingest` database login (may write `kb.*` only) | none | "cannot connect to the database" (the driver message is hidden as it may hold the address) |
| `EMBEDDER` | `fake` or `azure` | `fake` | any other value: error |
| `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_EMBED_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DIMENSIONS` | needed when `EMBEDDER=azure` | none | error lists the missing names, never values |
| `AZURE_OPENAI_EMBED_SEND_DIMENSIONS`, `AZURE_SMOKE` | optional | | |
| Rule | one database holds vectors of one embedder only; never mix fake and Azure vectors | | search quality collapses |

## 7. Findings for the reader (honest status)
- **The loading step is not in this copy.** `ingest/pipeline.py`, `ingest/store/__init__.py` and `ingest/reports/__init__.py` have **one line** each. `cli.py` says `loading is not built yet (tasks 541 to 545); use --dry-run`: `run` without `--dry-run` stops with exit code 2.
- The backend calls two commands that this CLI does not have or cannot do: `fieldserve-ingest run` (start-up corpus load, `scripts/localdb.py load_corpus`) and `fieldserve-ingest add <file> --id ... --type ...` (lead upload, `kb_admin/ingest.py add_command`). `add` is not a command at all (`invalid choice: 'add' (choose from 'run', 'validate')`).
- A stale build copy `build/lib/ingest/` has a 70-line `pipeline.py` and a 130-line `cli.py`, but its CLI also has only `run` and `validate`. The git history of this folder ends with the embedding step (merge PR #2, "FSA-544"). **Could not be confirmed:** which version the backend was written for.
- The `.git` data shows branch `main`, last commit 15 December 2026.
- Effect: documents already in the database keep working (search only reads `kb.*`), but loading new documents or the corpus on a fresh database does not complete until the pipeline is restored. See the Edge Cases master and the Setup Guide.

## 8. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Manifest wrong or file missing | whole run stops before any write | `loaders/metadata.py` |
| A document fails | others continue; nothing of it written | pipeline design, `RunReport` |
| Rotated RESTRICTED watermark read as text | ignored | `parsers/pdf.py` `_upright` |
| Repeated page headers | removed | `_drop_repeated` |
| Table split across chunks | table head repeated | `chunking._table_head` |
| Embedding service rate limit | retried with growing waits (5 tries) | `embedding` |
| Fake vectors into a hosted database | refused | `pgvector.is_local` |
| Chunk with a bad id or wrong vector size | refused before writing | `interface.check_document` |
| Restricted chunk leak | canary token detects it later | `tagging`, backend `verify.py` |
| Loading real documents | **Not handled** in this folder | `pipeline.py` one line |
