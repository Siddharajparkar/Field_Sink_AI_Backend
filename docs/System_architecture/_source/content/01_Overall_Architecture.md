# Overall Architecture of FieldServe AI

## 1. What the app does, in simple words
FieldServe AI helps a company that repairs machines (for example hospital monitors and baggage scanners) run its field service. A **customer** reports a problem to a chatbot called **SERVA**. The system works out the likely fault and a price estimate, offers the job to a suitable **engineer**, who gets an assistant called **FIXORA** that answers from the manuals and from fixes that worked before. The engineer records the work, the customer confirms, the books are settled, and the app **learns** from the finished job. A **service lead** supervises everything and approves the costly or risky parts.
Journey: **Intake → Triage → Dispatch → Copilot → Finish → Settle → Learning.**

## 2. Technology stack
| Layer | Technology (versions from the repositories) |
|---|---|
| Frontend | React 19.3.1, TypeScript 5.9.3, Vite 8.4.0, Tailwind 4.3.5, react-router 7.18.7, openapi-fetch 0.17.0 (typed client from the contract), msw 3 (mock mode), vitest 5 and Playwright 1.65 (tests); Node 22 |
| Backend | Python 3.12, FastAPI 0.165.0, uvicorn 0.55.0, SQLAlchemy 2.1.9, Alembic 1.20.1, LangGraph 1.2.24 (+ Postgres checkpoint 3.2.1), mcp 2.3.0, PyJWT 2.15.1, webauthn 3.1.0, Pillow 13.0.0, openai 3.60.0, httpx 0.29.0, jsonschema 4.26.0 |
| Database | PostgreSQL with pgvector (schemas `svc`, `app`, `kb`), row-level security, 21 migrations |
| AI services | Azure OpenAI (chat and embeddings), Azure AI Content Safety, Azure AI Vision, Azure Blob Storage, Azure Key Vault; optional Azure AI Search and Azure Communication email. All sit behind swappable adapters with fake versions for tests |
| Ingestion | Python 3.11, pdfplumber 0.11.11, psycopg 3.3.9, openai 3.60.0 |
| Hosting | One Ubuntu 24.04 VM on Azure: nginx, systemd, uvicorn; Key Vault for secrets |

## 3. Main architecture diagram
```mermaid
flowchart TD
  P["Customer · Engineer · Service lead"] --> FE["Frontend (React)<br/>screens, typed API client, offline outbox"]
  FE -->|"HTTPS /api/v1 and SSE"| API["Backend API (FastAPI)<br/>security, idempotency, modules"]
  API --> AG["LangGraph agents<br/>SERVA, FIXORA, triage, dispatch"]
  API --> JOB["Job queue and worker"]
  AG --> GW["Tool Gateway<br/>all agent writes"]
  AG --> MCP["MCP tool servers"]
  API --> PRV["Provider adapters"]
  PRV --> AZ["Azure: OpenAI, Safety,<br/>Vision, Blob, Key Vault"]
  API --> DB[("PostgreSQL + pgvector<br/>svc, app, kb")]
  GW --> DB
  ING["Ingestion CLI<br/>(third repo)"] --> DB
  CORP["corpus: PDFs + manifest"] --> ING
```

## 4. How the three repositories connect
| Link | Mechanism |
|---|---|
| Frontend to backend | HTTPS JSON at `/api/v1`, typed by the shared **contract** `contracts/openapi/fieldserve.v1.yaml` (v2.2.0). The backend owns the file; the frontend keeps a copy and regenerates its client (`npm run gen:api`); `npm run check:api` fails on drift. Live updates use server-sent events (`/notifications/stream`, `/copilot/sessions/{id}/stream`, chat stream). In development Vite proxies `/api` to the backend; in production the backend serves the built frontend |
| Backend to ingestion | The backend runs the ingestion CLI **as a subprocess** (`uv run fieldserve-ingest ...`) from the sibling folder, with `DATABASE_URL_INGEST` (a login that can write only `kb.*`), `EMBEDDER` and `CORPUS_DIR`. Both repos share the knowledge tables contract C2 (`kb.documents`, `kb.chunks`) |
| Ingestion to database | Writes `kb.documents`, `kb.chunks` (text, tsvector, 1536-dimension vector), `kb.ingestion_runs`, `kb.ingestion_errors` |
| Backend to AI services | Only through provider ports (`app/providers`); credentials from Key Vault into process memory |
| Corpus | The PDFs and `knowledge_base_metadata.json` in a `corpus` folder next to the repositories |
Not found in code: a shared package or a direct import between the repositories.

## 5. End-to-end request flow (customer report to learned fix)
```mermaid
sequenceDiagram
  participant C as Customer
  participant B as Backend
  participant A as AI graphs
  participant E as Engineer
  C->>B: chat message
  B->>A: safety, scope, intake
  A-->>B: create_ticket
  B->>B: gateway writes ticket
  B->>A: triage: fault, cost
  B->>E: offer (notification)
  E->>B: accept, start visit
  E->>A: ask FIXORA
  A-->>E: cited answer
  E->>B: notes, photo, finish
  C->>B: review
  B->>B: settle, learn case
```
Every step writes records: the audit log (`app.audit_log`), agent runs and steps (`app.agent_runs`, `app.agent_steps`), notifications, and the change-log trigger on key tables.

## 6. Data ingestion flow
```mermaid
flowchart TD
  A["PDF + manifest in corpus"] --> B["validate manifest"]
  B --> C["parse sections, tables, warnings"]
  C --> D["chunk about 400 tokens"]
  D --> E["tag access role and canary"]
  E --> F["embed in batches of 16"]
  F --> G["replace document in kb.chunks (one step)"]
  G --> H["backend hybrid search: keywords + vectors, role filter"]
  U["Lead uploads a file in the app"] --> V["kb_admin: validate, hash, blob, job ingest_run"] --> W["ingestion CLI as subprocess"] --> C
```
**Status note:** in the ingestion folder as found, steps from `parse` to `write` exist as code modules, but the pipeline that joins them (`pipeline.py`) and the CLI command that loads are not present, so the flow above works end to end only with a matching ingestion version (see Edge Cases master, case D7).

## 7. Cross-cutting design rules (found in the code)
- **Contract first:** the OpenAPI file, `jobs.yaml` and MCP json files are the source of truth; tests fail on drift.
- **Config, not constants:** 117 settings in `config/registry.yaml` (36 groups) with bounds; changes are validated, versioned and audited.
- **Least privilege:** five database roles (app, agent, worker, ingest, migrator); row-level security; agents never write SQL.
- **Fail closed:** no source means "No reliable source"; a failed safety check blocks; fakes are refused in production.
- **Swappable parts:** adapters and graphs and MCP servers are registered by one line each.
- **Audit everything that changes data:** gateway entries, database trigger, settings history, learning decisions, safety refusals.

## 8. Where to read next
Backend platform (02), config registry (03), auth (04), tickets (05), agents (06), LangGraph (07), MCP and gateway (08), retrieval (09), learning (10), photos and notifications (11), providers (12), audit (13), jobs and deployment (14), contracts and tests (15), frontend (16 to 19), ingestion (20), Edge Cases master, Setup Guide.
