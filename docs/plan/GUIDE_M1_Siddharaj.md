# Guide for M1 Siddharaj

> Synced with `dev.md` (same folder): the task tables there are copied from this guide. If they differ, tell M1 the same day. Differences between this guide and what Phase 0 built are in `dev.md` section 12.

**Deadline:** Sun 6 Dec 2026. **Start:** Mon 30 Nov, 09:30, after Phase 0 (tag `phase0-v1`).
**Your work:** 52 tasks, 91 SP. **42 SP** are planned by 6 Dec. The rest follows by date (section 5).

## 1. Your scope
You are the lead and the integrator. Tonight you build Phase 0. After that you own the **whole ingestion repo**, **retrieval** (hybrid search, knowledge MCP server, citations), the **learning loop** (case builder, duplicate checks, publish) and the **self-healing logic** (scoring, lessons, automatic gates, outcome monitor). You also own the contracts, the Single Source of Truth, the integration days and the final demo.

## 2. What you own
**Folders:**
- ingestion repo (everything)
- backend: `app/modules/retrieval/`, `app/modules/learning/`, `app/modules/feedback/`, `app/modules/mcp/servers/knowledge/`
- `contracts/index_schema.json`, `app/providers/*/interface.py` (C2, C8)
- `team/` documents (approve every edit to SSOT structure)

**Tables:** `kb.*`, `app.resolved_cases`, `app.case_links`, `app.lessons`, `app.recommendations`, `app.recommendation_outcomes`, `app.retrieval_logs`

**Contracts:** C2 index schema, C8 ports, C3 `knowledge-mcp` (and you approve every contract change)

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

> Foundation note: the list of foundation paths is `docs/FOUNDATION.md`. A foundation change is your own pull request with a version tag (`phase0-v1.1`). Teammates ask with `FOUNDATION CHANGE: what, why` and you answer within 2 hours.

## 3. What you get from Phase 0
- Backend repo (tag `phase0-v1`): FastAPI app with **all 59 contract operations answering from fixtures** under `/api/v1`, roles taken from the contract file, dev login, and **phone or email login with a one-time code**.
- The migration with **every table already created** (58 tables, schemas `svc`, `app`, `kb`), the config service (typed, versioned, audited, reloads within 60 s), the OTP service (random code, only a hash stored, 6 digits), the startup guard, ports with Fake adapters (plus Azure Blob, OpenAI chat and embedding adapters, tested only with stubs), graph shells, MCP stubs at `/mcp/<name>/mcp`, the worker, CI and 252 tests.
- All contracts in `contracts/`, `spec/`, `config/` and the fixtures in `fixtures/`. **The 12 ticket states and the sms-mcp tool names are a DRAFT** until M1 signs them off.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start. Your exact starting points are in `dev.md` (same folder), section for your name.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 541 | 155 Corpus: hand over the existing manuals, SOPs and... | M3 Fatema | Day 3 (Wed 2 Dec) | Build against the contract and fixtures until it is ready |
| 165 | 101 Provision Azure RG (India regions): PG Flex 16... | M5 Deepali | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 164 | 154 300 historical work orders generated from the... | M5 Deepali | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 182 | 156 60 labelled tickets with ground truth (+ ~10... | M5 Deepali | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 546 | 154 300 historical work orders generated from the... | M5 Deepali | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 560 | 193 Settle job: on OTP verified or 48 h → close WO... | M2 Gauri | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 560 | 116 Postgres job queue (jobs table, FOR UPDATE SKIP... | M3 Fatema | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 600 | 101 Provision Azure RG (India regions): PG Flex 16... | M5 Deepali | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 624 | 622 Failure capture API: engineer "fix did not work"... | M3 Fatema | Day 9 (Tue 8 Dec) | Take the next task and raise a blocker |
| 625 | 620 Migration: recommendations... | M2 Gauri | Day 8 (Mon 7 Dec) | Take the next task and raise a blocker |
| 700 | 694 Policy rules as data (rule format + evaluator)... | M2 Gauri | Day 7 (Sun 6 Dec) | Take the next task and raise a blocker |
| 698 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 194b | 194 Settle: a closed work order creates a CANDIDATE... | M3 Fatema | Day 12 (Fri 11 Dec) | Take the next task and raise a blocker |
| 564 | 194 Settle: a closed work order creates a CANDIDATE... | M3 Fatema | Day 12 (Fri 11 Dec) | Take the next task and raise a blocker |
| 643 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 9 (Tue 8 Dec) | Take the next task and raise a blocker |
| 635 | 626 Policy engine: money, safety and legal decisions... | M2 Gauri | Day 14 (Sun 13 Dec) | Take the next task and raise a blocker |
| 585 | 583 End-to-end scenario tests across all three repos... | M5 Deepali | Day 15 (Mon 14 Dec) | Take the next task and raise a blocker |
| 703 | 702 Regression gate (nightly): replay the evaluation... | M5 Deepali | Day 15 (Mon 14 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 676 Acceptance criteria with the manager: measurable... | M5 Deepali | 677 | Day 2 (Tue 1 Dec) |
| 545 Upserter: id doc:section:chunk, content-hash... | M3 Fatema | 194 | Day 3 (Wed 2 Dec) (they use fixtures first) |
| 545 Upserter: id doc:section:chunk, content-hash... | M2 Gauri | 552 | Day 3 (Wed 2 Dec) (they use fixtures first) |
| 162 Hybrid retrieval via Azure AI Search: one request... | M3 Fatema | 173 | Day 4 (Thu 3 Dec) (they use fixtures first) |
| 162 Hybrid retrieval via Azure AI Search: one request... | M4 Priyanshu | 168 | Day 4 (Thu 3 Dec) (they use fixtures first) |
| 182 Copilot vision_extract for error-screen / label... | M5 Deepali | 640 | Day 4 (Thu 3 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 629 | Day 4 (Thu 3 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 634 | Day 4 (Thu 3 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 669 | Day 4 (Thu 3 Dec) |
| 166 Provider adapters (LLM, Embedder, VectorStore... | M3 Fatema | 420 | Day 5 (Fri 4 Dec) (they use fixtures first) |
| 184 Copilot cited_answer with [S#] citations +... | M3 Fatema | 222 | Day 5 (Fri 4 Dec) |
| 393 knowledge-mcp server: search_documents... | M5 Deepali | 395 | Day 6 (Sat 5 Dec) |
| 612 Design fast path: tier 1 exact + symptom match... | M2 Gauri | 620 | Day 7 (Sun 6 Dec) |
| 631 Fast path tier 2: one vector search over active... | M3 Fatema | 634 | Day 9 (Tue 8 Dec) |
| 628 Retrieval returns worked AND failed cases and... | M3 Fatema | 629 | Day 10 (Wed 9 Dec) |
| 632 Staleness: cases store source document versions... | M5 Deepali | 671 | Day 11 (Thu 10 Dec) |
| 633 Shadow mode: run full RAG in the background for... | M5 Deepali | 678 | Day 11 (Thu 10 Dec) |
| 633 Shadow mode: run full RAG in the background for... | M5 Deepali | 695 | Day 11 (Thu 10 Dec) |
| 700 Automatic gates for learning (no human): evidence... | M3 Fatema | 704 | Day 11 (Thu 10 Dec) |
| 564 Duplicate outcome: do not ingest; link the work... | M2 Gauri | 626 | Day 13 (Sat 12 Dec) |
| 565 Recurring-issue recommendation: Triage and... | M4 Priyanshu | 572 | Day 13 (Sat 12 Dec) (they use fixtures first) |
| 643 Index gate-passed image cases (caption + text... | M5 Deepali | 644 | Day 13 (Sat 12 Dec) |
| 566 Continuous-ingestion tests: same case twice... | M5 Deepali | 583 | Day 14 (Sun 13 Dec) |
| 635 Calibrate duplicate threshold on auto-generated... | M5 Deepali | 695 | Day 15 (Mon 14 Dec) |
| 703 Outcome monitor and circuit breaker: per-lesson... | M3 Fatema | 704 | Day 16 (Tue 15 Dec) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 30 Nov (Phase 1), 6 SP
- **524** (2 SP, tier A) Split the repo skeleton into three repos (frontend, backend, ingestion); CODEOWNERS; shared contracts (index schema, OpenAPI)
  - Where: backend: see module in SSOT
  - Done when: Three repos exist with README, CI stub and owners
  - Phase 0 built: the backend repo has the final folder structure, CODEOWNERS (all five handles), the pull request template, CI and every contract file. Left: create the two other repos with README, CI stub and owners, and copy the contracts in.
- **540** (2 SP, tier A) Ingestion repo bootstrap: package layout, config, CLI (ingest run), Dockerfile, lint + test CI, Fake providers
  - Where: ingestion: repo root, ingest/cli.py, ingest/config.py
  - Done when: ingest run --dry-run works locally with fakes
  - After your own: 524
  - Phase 0 built: the ingestion repo base is only README, `contracts/index_schema.json`, CI placeholder and folder list. Left: package layout, config, CLI, lint and test CI, Fake providers. A Dockerfile is not needed on laptops (D-017); the deploy Dockerfile is task 600.
- **541** (2 SP, tier A) Source loader: read corpus from Blob / local folder, manifest per document (doc_id, product_id, acl_role, version)
  - Where: ingestion: ingest/loaders
  - Done when: Every corpus file appears once in the manifest with its ACL role
  - Depends: use fixtures until 155 (M3, Day 3)
  - After your own: 540

### Day 2: Tue 1 Dec (Phase 1), 6 SP
- **165** (2 SP, tier A) Ingestion repo: VectorStore interface + Azure AI Search index (fieldserve-kb) + FakeVectorStore; index schema is the contract shared with the backend
  - Where: ingestion: ingest/providers
  - Done when: Index created from code; search via interface works with Fake and Azure
  - Depends: needs 101 (M5, Day 1)
  - Phase 0 built: the backend has the VectorStore port (`app/providers/vectorstore/interface.py`) and an in-memory `FakeVectorStore`. Left: the ingestion copy of the interface and the Azure AI Search adapter (`azure.py` is a stub; the SDK needs your approval, log it in `team/DECISIONS.md`).
- **542** (3 SP, tier A) Parser: PDF to sections with section_ref (headings + page), keeps tables and warning boxes
  - Where: ingestion: ingest/parsers
  - Done when: Every section has a stable section_ref; sample of 10 sections checked by hand
  - After your own: 541
  - Phase 0 built: nothing yet: the ingestion repo has no code.
- **676** (1 SP, tier B) Acceptance criteria with the manager: measurable targets (diagnosis accuracy on the real-engineer set, auto-triage rate, safety refusals) and the demo scenarios
  - Where: docs/ (one-page note in the repo)
  - Done when: Targets and scenarios signed off

### Day 3: Wed 2 Dec (Phase 2), 6 SP
- **543** (2 SP, tier A) Chunker (~400 tokens, 15 % overlap) with metadata (doc, section, product, ACL)
  - Where: ingestion: ingest/chunking
  - Done when: No chunk crosses a section; overlap verified by test
  - After your own: 542
- **544** (2 SP, tier A) Embedder step: batches of 16 via the Embedder interface, retry with backoff, Fake embedder for tests
  - Where: ingestion: ingest/embedding
  - Done when: Run with Azure and with Fake gives the same chunk ids
  - After your own: 543, 165
- **545** (2 SP, tier A) Upserter: id doc:section:chunk, content-hash idempotent, remove stale chunks, register kb.documents and an ingest run record
  - Where: ingestion: ingest/store
  - Done when: Running twice changes nothing; stale chunks removed on re-run
  - After your own: 544, 165

### Day 4: Thu 3 Dec (Phase 2), 6 SP
- **162** (2 SP, tier A) Hybrid retrieval via Azure AI Search: one request = BM25 + vector + ACL filter, native RRF; Postgres re-check of doc_id; computed confidence inputs
  - Where: backend: app/modules/retrieval
  - Done when: Top-4 contains the gold section for ≥ 90 % of the 40 dev Q&A; restricted docs never returned to the wrong role
  - After your own: 545
  - Phase 0 built: `app/modules/retrieval/router.py` serves `/kb/documents`, `/kb/sections/{chunk_id}` and `/kb/retrieval-logs` from the fixture chunks. Keep those response shapes (contract C1); the `Embedder` and `VectorStore` ports and their Fakes exist.
- **164** (1 SP, tier A) Similar-WO search in backend retrieval: fault code + model match in SQL, plus resolved cases from the KB through hybrid search
  - Where: backend: app/modules/retrieval
  - Done when: Returns ≥ 3 similar closed WOs for a seeded fault
  - Depends: needs 154 (M5, Day 2)
  - Phase 0 built: `similar_work_orders` exists in the knowledge MCP stub and answers from `fixtures/resolved_cases.json`.
- **182** (1 SP, tier A) Copilot vision_extract for error-screen / label photos (attachment_id)
  - Where: backend: app/modules/agents/graphs/copilot
  - Done when: Error code read correctly on sample photos
  - Depends: needs 156 (M5, Day 2)
- **183** (2 SP, tier A) Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency + no-reliable-source
  - Where: backend: app/modules/agents/graphs/copilot + app/modules/retrieval
  - Done when: Out-of-corpus question → explicit “no reliable source”
  - After your own: 162
  - Phase 0 built: the knowledge MCP stub (`app/modules/mcp/servers/knowledge/server.py`) and its contract (`contracts/mcp/knowledge-mcp.json`) exist; `tests/unit/test_mcp_stubs.py` checks names and inputs. The copilot graph is a shell in `app/modules/agents/graphs/copilot/`.

### Day 5: Fri 4 Dec (Phase 3), 6 SP
- **166** (2 SP, tier A) Provider adapters (LLM, Embedder, VectorStore, Guard, Notifier, OTP delivery, Blob) + 10 s timeout / 3-failure switch + /healthz + degraded flag
  - Where: backend: app/providers (adapters) and ingestion: ingest/providers
  - Done when: /healthz shows active providers; degraded banner appears when one is down
  - After your own: 165
  - Phase 0 built: Fake adapters exist for all 8 ports; Azure adapters exist for Blob, OpenAI chat and embeddings (tested with stub clients only, not against real Azure). The plan's `Mailer` is the `Notifier` and `OtpDelivery` ports. Left: Azure VectorStore, Guard, Notifier and OtpDelivery adapters, the 10 s timeout and 3-failure switch, `/healthz`, the degraded flag.
- **184** (3 SP, tier A) Copilot cited_answer with [S#] citations + verifier + canary scan
  - Where: backend: app/modules/agents/graphs/copilot + app/modules/retrieval
  - Done when: Zero unverifiable citations on 40-question set
  - After your own: 183
- **549** (1 SP, tier A) ACL and product tagging on every chunk (acl_role, product_id) + canary tokens in restricted bulletins
  - Where: ingestion: ingest/tagging
  - Done when: Leakage canary never appears in a customer-role search
  - After your own: 543
  - Phase 0 built: chunk fields `acl_role`, `product_id`, `doc_type` are in `contracts/index_schema.json` and the fixture chunks.

### Day 6: Sat 5 Dec (Phase 3), 6 SP
- **393** (2 SP, tier A) knowledge-mcp server: search_documents, get_section, similar_work_orders, propose_kb_entry
  - Where: backend: app/modules/mcp/servers/knowledge
  - Done when: Uncertified token never receives restricted chunks
  - After your own: 162
  - Phase 0 built: the stub server answers the four tools from the fixtures and is mounted at `/mcp/knowledge/mcp` in dev and test only. Replace the stub; keep the tool names and inputs (contract test).
- **523** (2 SP, tier A) Ingestion design: initial bulk run (parse, chunk, embed, upsert, idempotent ids) and continuous learning flow with the duplicate rule (fingerprint + semantic threshold)
  - Where: docs/ (design note in the ingestion repo)
  - Done when: Flow diagram + duplicate-rule decision table agreed with Fatema and Gauri
- **546** (2 SP, tier A) Initial bulk ingestion of the full corpus plus the 300 historical work orders as resolved cases into dev; validation report (counts, orphans, 10 spot searches)
  - Where: ingestion: ingest/pipeline.py (run once, result in reports/)
  - Done when: Report shows 0 orphans and the 10 spot searches return the right section
  - Depends: needs 154 (M5, Day 2)
  - After your own: 545

### Day 7: Sun 6 Dec (Phase 4), 6 SP
- **522** (2 SP, tier B) Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL filter, RRF), top-8 to top-4, citations, confidence formula
  - Where: docs/ (design note)
  - Done when: One page per step with inputs, outputs and failure path
- **550** (2 SP, tier A) Query rewrite + embed query + Postgres re-check that each hit is still an active document the role may read
  - Where: backend: app/modules/retrieval
  - Done when: A document deactivated in Postgres never reaches the answer
  - After your own: 162, 166
- **560** (1 SP, tier B) Learn-from-closed-work-order trigger: Settle emits an event and a learn_case job picks it up (retries, dead-letter)
  - Where: backend: app/modules/learning
  - Done when: Closing a work order enqueues exactly one learn_case job
  - Depends: needs 193 (M2, Day 4); needs 116 (M3, Day 1)
  - Phase 0 built: job type `learn_case` is in `contracts/jobs.yaml` with a stub handler (`app/jobs/handlers/learn_case.py`); the queue and worker are built (`app/jobs/runner.py`).
- **612** (1 SP, tier B) Design fast path: tier 1 exact + symptom match, tier 2 vector, gate, staleness, shadow comparison
  - Where: docs/ (one-page note in the repo)
  - Done when: Decision table for hit / miss / blocked
  - After your own: 522

### After 6 Dec (rest of the scope)

**Mon 7 Dec** (Day 8), 6 SP
- **547** (1 SP, tier B) Incremental re-ingest: only changed documents (content hash), single-document mode used by the KB admin re-ingest button
  - Where: ingestion: ingest/pipeline.py
  - Done when: Changed document re-indexed in under 1 min; unchanged documents skipped
  - After your own: 545
- **561** (2 SP, tier B) Resolved-case builder: structured summary (model, fault code, symptoms, root cause, fix steps, parts, hours) with personal data removed
  - Where: backend: app/modules/learning
  - Done when: Summary passes schema validation; no names, phones or emails in the text
  - After your own: 560
- **562** (1 SP, tier B) Exact-duplicate check: fingerprint of model + fault code + root cause + fix; same fingerprint means the case is NOT ingested again
  - Where: backend: app/modules/learning
  - Done when: Second identical case is skipped; fingerprint stored with the existing entry
  - After your own: 561
- **563** (2 SP, tier B) Semantic near-duplicate check: embed the case, search resolved cases of the same model + fault code; similarity at or above the threshold (default 0.92, admin-tunable)...
  - Where: backend: app/modules/learning
  - Done when: A reworded copy of an existing case is detected as duplicate
  - After your own: 562, 165

**Tue 8 Dec** (Day 9), 6 SP
- **600** (2 SP, tier B) Ingestion repo CI/CD: build image, push to ACR, run as an on-demand Container Apps Job
  - Where: ingestion: .github/workflows
  - Done when: Merge to main builds the job; a manual run starts from the portal or CLI
  - Depends: needs 101 (M5, Day 1)
  - After your own: 540
- **630** (2 SP, tier B) Fast path tier 1: exact match (model + fault code, asset history) + symptom match + top 2 alternatives + success rate shown
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Wrong-fault-code case is not returned as the answer
  - After your own: 612, 164
- **631** (2 SP, tier B) Fast path tier 2: one vector search over active (gate-passed) resolved cases only, threshold and gate (active, good record, no failure flag)
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Unapproved or failed cases never come back
  - After your own: 630, 165

**Wed 9 Dec** (Day 10), 6 SP
- **601** (1 SP, tier B) Run the initial bulk ingestion on the deployed environment and smoke-test retrieval
  - Where: ingestion: jobs/ + Azure (record result in SSOT)
  - Done when: Deployed API answers 5 sample questions with citations
  - After your own: 600, 546
- **624** (2 SP, tier B) reflect_failure job (automated): LLM only formats the lesson from the engineer-supplied cause and fix; lesson without engineer facts is held, never published
  - Where: backend: app/jobs + app/modules/feedback
  - Done when: Lesson matches the engineer text; invented cause is rejected by the check
  - Depends: needs 622 (M3, Day 9)
  - After your own: 561
  - Phase 0 built: job type `reflect_failure` is in `contracts/jobs.yaml` with a stub handler.
- **625** (2 SP, tier B) Entry scoring: success / failure counts, caution flag after 1 attributed failure, demotion only after repeated failures, confidence penalty
  - Where: backend: app/modules/feedback
  - Done when: One failure never demotes a good fix
  - Depends: needs 620 (M2, Day 8)
  - After your own: 624
- **628** (1 SP, tier B) Retrieval returns worked AND failed cases and exposes an "already tried" block to the graphs
  - Where: backend: app/modules/retrieval
  - Done when: Failed entry appears with its failure note
  - After your own: 625, 164

**Thu 10 Dec** (Day 11), 6 SP
- **632** (2 SP, tier B) Staleness: cases store source document versions; a changed document marks them stale; automatic re-validation job
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Updated bulletin makes dependent cases stale within one run
  - After your own: 631, 547
- **633** (2 SP, tier B) Shadow mode: run full RAG in the background for fast-path hits, compare and log disagreement and timings
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Disagreement rate and latency visible per tier
  - After your own: 631, 162
- **700** (2 SP, tier B) Automatic gates for learning (no human): evidence gate, safety classifier (safety-critical lessons are stored as advisory notes next to the official SOP and never change...
  - Where: backend: app/modules/feedback (gates)
  - Done when: Safety-critical lesson never alters an SOP step; contradictions resolve without a person
  - Depends: needs 694 (M2, Day 7)
  - After your own: 625

**Fri 11 Dec** (Day 12), 6 SP
- **163** (1 SP, tier B) Section viewer API (ACL-checked) behind citation chips
  - Where: backend: app/modules/retrieval + the module's `router.py`
  - Done when: Forbidden section → 404 (not 403) to avoid existence leak
  - After your own: 162
  - Phase 0 built: `GET /kb/sections/{chunk_id}` already answers 404 for an unknown chunk (fixtures). Left: the ACL check and 404 for a forbidden section.
- **548** (2 SP, tier B) Ingestion tests: parser and chunker unit tests, idempotency (run twice, no change), Fake vs Azure parity
  - Where: ingestion: tests/
  - Done when: Tests run in the ingestion repo CI and pass
  - After your own: 545
- **672** (1 SP, tier C) Contract tests: index schema and chunk id checked in both the ingestion and backend CI
  - Where: backend: .github/workflows + infra/
  - Done when: Schema change fails the other repo build
  - After your own: 524, 545
  - Phase 0 built: `scripts/check_contract_versions.py` and the CI step exist in the backend (they skip when no copy is present). Left: the ingestion CI side.
- **698** (2 SP, tier B) Dynamic catalogue and taxonomy: fault codes, products and safety tags read from the database; ingestion registers new ones; no code deploy
  - Where: ingestion: ingest/store + backend: app/modules/core (catalogue tables)
  - Done when: New fault code appears in retrieval and vision checks after ingestion only
  - Depends: needs 690 (M2, Day 3)
  - After your own: 545

**Sat 12 Dec** (Day 13), 6 SP
- **194b** (1 SP, tier C) Settle to ingestion path: publish a gate-passed KB entry: embed + upsert into Azure AI Search and register in kb.documents (backend continuous-ingestion pipeline)
  - Where: backend: app/modules/learning (publish) + app/providers
  - Done when: Approved entry is retrievable by hybrid search within 1 min; failure leaves the entry pending
  - Depends: needs 194 (M3, Day 12)
  - After your own: 545
  - Phase 0 built: port `VectorStore` and `Embedder` Fakes exist; `kb.documents` and `kb.chunks` tables exist (migration 0001).
- **564** (1 SP, tier B) Duplicate outcome: do not ingest; link the work order to the existing entry and raise its occurrence count. Novel outcome: create a candidate entry; automatic gates...
  - Where: backend: app/modules/learning
  - Done when: Duplicate leaves the index unchanged; novel case appears in the approvals queue
  - Depends: needs 194 (M3, Day 12)
  - After your own: 563
- **565** (2 SP, tier B) Recurring-issue recommendation: Triage and Copilot use the matching resolved case (fix, parts, occurrence count) when the same issue comes again
  - Where: backend: app/modules/agents + app/modules/retrieval
  - Done when: Second ticket with the same fault shows the earlier fix as a cited recommendation
  - After your own: 564, 164
- **643** (2 SP, tier B) Index gate-passed image cases (caption + text embedding, doc_type image_case) and similar-case lookup by photo description
  - Where: backend: app/modules/images + app/modules/learning
  - Done when: Lookup returns earlier cases with photos
  - Depends: needs 641 (M5, Day 9)
  - After your own: 194b

**Sun 13 Dec** (Day 14), 6 SP
- **354** (2 SP, tier C) Phase 2 deploy, demo, retro
  - Where: backend: .github/workflows + infra/
  - Done when: Demo: offer accept/reject + SMS Happy OTP
- **566** (2 SP, tier C) Continuous-ingestion tests: same case twice ingests once, reworded case is not ingested, new case ingests only after it passes the automatic gates
  - Where: backend: tests/ (continuous ingestion)
  - Done when: All three cases pass in CI
  - After your own: 564
- **681** (2 SP, tier C) Fast-path tests: wrong-fault-code case, stale case, failed case blocked, shadow disagreement
  - Where: backend: tests/ (fast path)
  - Done when: All four cases pass
  - After your own: 633, 632

**Mon 14 Dec** (Day 15), 4 SP
- **231** (2 SP, tier C) Architecture diagram + decision records (ADRs): as-built update after Phase 1
  - Where: docs/ (one-page note in the repo)
  - Done when: Reviewed by whole team
- **635** (2 SP, tier B) Calibrate duplicate threshold on auto-generated labelled pairs, start strict, ambiguous band goes through the policy engine; duplicates still update stats (parts, hours)
  - Where: backend: app/modules/learning (threshold calibration)
  - Done when: Precision target met on the pair set; threshold stored in settings
  - Depends: needs 626 (M2, Day 14)
  - After your own: 563

**Tue 15 Dec** (Day 16), 3 SP
- **585** (1 SP, tier C) Bug triage and fixes before Phase 1 demo (own area)
  - Where: backend: app/modules/agents
  - Done when: No open blocker in own area
  - Depends: needs 583 (M5, Day 15)
- **703** (2 SP, tier C) Outcome monitor and circuit breaker: per-lesson repeat-fault and failure rates; automatic disable and quarantine; global learning freeze that resumes when evaluation...
  - Where: backend: app/modules/feedback (monitor, breaker)
  - Done when: Injected bad lesson is quarantined without a person
  - Depends: needs 702 (M5, Day 15)
  - After your own: 625

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 182, they need 393, they need 566, they need 632, they need 633, they need 635 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 162, they need 166, they need 183, they need 184, they need 545, they need 628 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 545, they need 564, they need 612, you need 193, you need 620, you need 626 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 162, they need 565 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

## 7. How to check your work is done
A task is Done when **all** are true:
1. Its **Done when** check above passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. Your pull request is approved by a teammate and merged to `main`.
4. README or docs are updated if you changed how something is used.
5. You added your row to `CHANGELOG.md`.
6. You set the task to Done in SSOT section 6.
7. You posted `HANDOVER` if anyone depends on it.

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Thu 3 Dec) and 2 (Sat 5 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

## 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the backend repo and the ingestion repo. You need Python 3.11 or newer and `uv`.
2. `uv sync --frozen`
3. `uv run pytest -q`. All tests pass (about one minute; it starts its own throwaway Postgres, nothing to install).
4. `uv run uvicorn app.main:app --reload`, then open `/health` (you see `{"status":"ok"}`) and `/docs`.
5. Call the dev login for your role. PowerShell: `Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/dev-login -ContentType application/json -Body '{"role":"lead"}'`
6. Run your own module's tests (`uv run pytest -q`, and `pytest` in the ingestion repo). Read your module README.
7. **Do not run any migration.** Tables already exist on the shared database; local dev needs no database. Migrations follow Part 3.4.
8. Post `READY` or `BLOCKED <why>` in the channel.

## 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

## 10. Rules to remember
- No shell scripts. Python or Node programs only.
- No vectors in Postgres. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.
