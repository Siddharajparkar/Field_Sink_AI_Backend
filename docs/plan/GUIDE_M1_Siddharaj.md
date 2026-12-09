# Guide for M1 Siddharaj

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 47 tasks, 83 SP. All of it is planned by Day 14 (Sun 20 Dec).

## 1. Your scope
You are the lead and the integrator. Tonight you build Phase 0. After that you own the **whole ingestion repo**, **retrieval** (hybrid search, knowledge MCP server, citations), the **learning loop** (case builder, duplicate checks, publish) and the **self-healing logic** (scoring, lessons, automatic gates, outcome monitor). You also own the contracts, the Single Source of Truth, the integration days and the final demo.

## 2. What you own
**Folders:**
- ingestion repo (everything)
- backend: `app/modules/retrieval/`, `app/modules/learning/`, `app/modules/feedback/`, `app/modules/mcp/servers/knowledge/`
- `contracts/kb_chunks.md`, `app/providers/*/interface.py` (C2, C8)
- `team/` documents (approve every edit to SSOT structure)

**Tables:** `kb.*`, `app.resolved_cases`, `app.case_links`, `app.lessons`, `app.recommendations`, `app.recommendation_outcomes`, `app.retrieval_logs`

**Contracts:** C2 index schema, C8 ports, C3 `knowledge-mcp` (and you approve every contract change)

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

## 3. What you get from Phase 0
- You built it. Check Part 4.3 and the hand-off message before Day 1.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 541 | 155 Corpus: hand over the existing manuals, SOPs and... | M3 Fatema | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 165 | 101 Provision Azure resource group (India regions)... | M5 Deepali | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 164 | 154 300 historical work orders generated from the... | M5 Deepali | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 182 | 156 60 labelled tickets with ground truth (+ ~10... | M5 Deepali | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 546 | 154 300 historical work orders generated from the... | M5 Deepali | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 727 | 116 Postgres job queue (jobs table, FOR UPDATE SKIP... | M3 Fatema | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 560 | 193 Settle job: on review submitted or 48 h without... | M2 Gauri | Day 4 (Thu 10 Dec) | Take the next task and raise a blocker |
| 560 | 116 Postgres job queue (jobs table, FOR UPDATE SKIP... | M3 Fatema | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 564 | 194 Settle: a closed work order creates a CANDIDATE... | M3 Fatema | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 194b | 194 Settle: a closed work order creates a CANDIDATE... | M3 Fatema | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 624 | 622 Failure capture API: engineer "fix did not work"... | M3 Fatema | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 625 | 620 Migration: recommendations... | M2 Gauri | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 600 | 101 Provision Azure resource group (India regions)... | M5 Deepali | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 698 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 643 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 720 pgvector migration: extension, kb.chunks (text... | M2 Gauri | 722 | Day 2 (Tue 8 Dec) (they use fixtures first) |
| 721 RLS design note: DB roles (app, agent, worker... | M2 Gauri | 722 | Day 2 (Tue 8 Dec) |
| 162 Hybrid retrieval in PostgreSQL: one SQL for... | M3 Fatema | 173 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 162 Hybrid retrieval in PostgreSQL: one SQL for... | M4 Priyanshu | 168 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 545 Upserter: id doc:section:chunk, content-hash... | M3 Fatema | 194 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 545 Upserter: id doc:section:chunk, content-hash... | M2 Gauri | 552 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 182 Copilot vision_extract for error-screen / label... | M5 Deepali | 640 | Day 5 (Fri 11 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 629 | Day 5 (Fri 11 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 634 | Day 5 (Fri 11 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 669 | Day 5 (Fri 11 Dec) |
| 184 Copilot cited_answer with [S#] citations +... | M3 Fatema | 222 | Day 5 (Fri 11 Dec) |
| 166 Provider adapters (LLM, Embedder, VectorStore... | M3 Fatema | 420 | Day 6 (Sat 12 Dec) (they use fixtures first) |
| 393 knowledge-mcp server: search_documents... | M5 Deepali | 395 | Day 7 (Sun 13 Dec) |
| 727 Backend upload API (admin and lead only): store... | M4 Priyanshu | 728 | Day 7 (Sun 13 Dec) (they use fixtures first) |
| 612 Design fast path: tier 1 exact + symptom match... | M2 Gauri | 620 | Day 8 (Mon 14 Dec) |
| 563 Semantic near-duplicate check: embed the case... | M2 Gauri | 635 | Day 9 (Tue 15 Dec) |
| 564 Duplicate outcome: do not ingest; link the work... | M4 Priyanshu | 566 | Day 9 (Tue 15 Dec) |
| 564 Duplicate outcome: do not ingest; link the work... | M2 Gauri | 626 | Day 9 (Tue 15 Dec) |
| 631 Fast path tier 2: one vector search over active... | M3 Fatema | 634 | Day 10 (Wed 16 Dec) |
| 676 Acceptance criteria with the manager: measurable... | M5 Deepali | 677 | Day 10 (Wed 16 Dec) |
| 625 Entry scoring: success / failure counts, caution... | M5 Deepali | 700 | Day 11 (Thu 17 Dec) |
| 628 Retrieval returns worked AND failed cases and... | M3 Fatema | 629 | Day 11 (Thu 17 Dec) |
| 632 Staleness: cases store source document versions... | M5 Deepali | 671 | Day 12 (Fri 18 Dec) |
| 632 Staleness: cases store source document versions... | M4 Priyanshu | 681 | Day 12 (Fri 18 Dec) |
| 633 Shadow mode: run full RAG in the background for... | M5 Deepali | 678 | Day 12 (Fri 18 Dec) |
| 633 Shadow mode: run full RAG in the background for... | M4 Priyanshu | 681 | Day 12 (Fri 18 Dec) |
| 565 Recurring-issue recommendation: Triage and... | M4 Priyanshu | 572 | Day 14 (Sun 20 Dec) (they use fixtures first) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 7 Dec (Phase 1), 6 SP
- **524** (2 SP, tier A) Split the repo skeleton into three repos (frontend, backend, ingestion); CODEOWNERS; shared contracts (index schema, OpenAPI)
  - Where: backend: see module in SSOT
  - Done when: Three repos exist with README, CI stub and owners
  - Why: Three repos need one shared base so nobody waits.
  - How (sub-tasks):
    1. Create the three repos.
    2. Add CODEOWNERS and the pull request template.
    3. Add the shared contract files.
    4. Protect main.
    5. (Phase 0 covers this; tick it when the tag exists.)
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **540** (2 SP, tier A) Ingestion repo bootstrap: package layout, config, CLI (ingest run), lint + test CI, Fake providers
  - Where: ingestion: repo root, ingest/cli.py, ingest/config.py
  - Done when: ingest run --dry-run works locally with fakes
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 524
- **541** (2 SP, tier A) Source loader: read corpus from Blob / local folder, manifest per document (doc_id, product_id, acl_role, version)
  - Where: ingestion: ingest/loaders
  - Done when: Every corpus file appears once in the manifest with its ACL role
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 155 (M3, Day 4)
  - After your own: 540

### Day 2: Tue 8 Dec (Phase 1), 6 SP
- **542** (3 SP, tier A) Parser: PDF to sections with section_ref (headings + page), keeps tables and warning boxes
  - Where: ingestion: ingest/parsers
  - Done when: Every section has a stable section_ref; sample of 10 sections checked by hand
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 541
- **720** (2 SP, tier A) pgvector migration: extension, kb.chunks (text, vector, tsvector, ACL columns), HNSW + GIN indexes, kb.documents link
  - Where: backend: app/db/migrations (kb.chunks)
  - Done when: Migration runs up and down; one test row returns from vector and keyword search
  - Why: The knowledge base lives inside PostgreSQL now. It needs a table.
  - How (sub-tasks):
    1. Write one Alembic migration: enable `vector`, create `kb.chunks` (text, embedding, tsvector, acl_role, product_id), HNSW index on the vector, GIN index on the tsvector.
    2. Run up and down.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 540
- **721** (1 SP, tier A) RLS design note: DB roles (app, agent, worker, ingest, migrator), per-transaction context, policy list per table, FORCE RLS
  - Where: docs/RLS.md in the backend repo
  - Done when: Note reviewed by Gauri and Fatema; table list agreed
  - Why: Row level security must be planned before it is coded.
  - How (sub-tasks):
    1. Write a one-page note: DB roles, the per-request setting, which tables get policies, which role may do what.
    2. Review with M2 and M3.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 3: Wed 9 Dec (Phase 1), 6 SP
- **165** (2 SP, tier A) Ingestion repo: VectorStore interface + pgvector store (kb.chunks) + FakeVectorStore; table schema is the contract shared with the backend
  - Where: ingestion: ingest/providers
  - Done when: Index created from code; search via interface works with Fake and Azure
  - Why: Ingestion and backend must agree on the table.
  - How (sub-tasks):
    1. Define a VectorStore interface.
    2. Write the pgvector implementation over `kb.chunks`.
    3. Write a Fake for tests.
    4. Keep the table schema as the shared contract.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 101 (M5, Day 1)
  - After your own: 720
- **543** (2 SP, tier A) Chunker (~400 tokens, 15 % overlap) with metadata (doc, section, product, ACL)
  - Where: ingestion: ingest/chunking
  - Done when: No chunk crosses a section; overlap verified by test
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 542
- **544** (2 SP, tier A) Embedder step: batches of 16 via the Embedder interface, retry with backoff, Fake embedder for tests
  - Where: ingestion: ingest/embedding
  - Done when: Run with Azure and with Fake gives the same chunk ids
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 543, 165

### Day 4: Thu 10 Dec (Phase 2), 6 SP
- **162** (3 SP, tier A) Hybrid retrieval in PostgreSQL: one SQL for full-text rank + pgvector rank + ACL filter, merged by rank fusion (RRF) in code
  - Where: backend: app/modules/retrieval
  - Done when: Top-4 contains the gold section for ≥ 90 % of the 40 dev Q&A; restricted docs never returned to the wrong role
  - Why: Search is the heart of the Copilot.
  - How (sub-tasks):
    1. Write one SQL: full-text rank, vector rank, ACL filter.
    2. Merge the two ranks with rank fusion (RRF) in Python.
    3. Return top 8 with chunk ids.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 545
- **164** (1 SP, tier A) Similar-WO search in backend retrieval: fault code + model match in SQL, plus resolved cases from the KB through hybrid search
  - Where: backend: app/modules/retrieval
  - Done when: Returns ≥ 3 similar closed WOs for a seeded fault
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 154 (M5, Day 2)
- **545** (2 SP, tier A) Upserter: id doc:section:chunk, content-hash idempotent, remove stale chunks, register kb.documents and an ingest run record
  - Where: ingestion: ingest/store
  - Done when: Running twice changes nothing; stale chunks removed on re-run
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 544, 165

### Day 5: Fri 11 Dec (Phase 2), 6 SP
- **182** (1 SP, tier A) Copilot vision_extract for error-screen / label photos (attachment_id)
  - Where: backend: app/modules/agents/graphs/copilot
  - Done when: Error code read correctly on sample photos
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 156 (M5, Day 2)
- **183** (2 SP, tier A) Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency + no-reliable-source
  - Where: backend: app/modules/agents/graphs/copilot + app/modules/retrieval
  - Done when: Out-of-corpus question → explicit “no reliable source”
  - Why: Agents reach systems only through tools. Tools are allow-listed and audited.
  - How (sub-tasks):
    1. Write the tool schema first.
    2. Build the tool.
    3. Allow it for named graphs only.
    4. Test scope and the Tool Gateway.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 162
- **184** (3 SP, tier A) Copilot cited_answer with [S#] citations + verifier + canary scan
  - Where: backend: app/modules/agents/graphs/copilot + app/modules/retrieval
  - Done when: Zero unverifiable citations on 40-question set
  - Why: Engineers need answers they can check.
  - How (sub-tasks):
    1. Build the answer with [S#] citations.
    2. A verifier checks every citation exists in the retrieved sections.
    3. A canary scan blocks restricted text.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 183

### Day 6: Sat 12 Dec (Phase 2), 6 SP
- **166** (3 SP, tier A) Provider adapters (LLM, Embedder, VectorStore, Guard, Mailer, Blob) for Foundry + 10 s timeout / 3-failure switch; any stack swappable by config
  - Where: backend: app/providers (adapters) and ingestion: ingest/providers
  - Done when: /healthz shows active providers; degraded banner appears when one is down
  - Why: Any stack must be swappable. Adapters make that true.
  - How (sub-tasks):
    1. One interface per service (LLM, Embedder, VectorStore, Guard, Mailer, Blob).
    2. One Foundry adapter and one Fake each.
    3. Select by config.
    4. Add a 10 second timeout and a switch after 3 failures.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 165
- **546** (2 SP, tier A) Initial bulk ingestion of the full corpus plus the 300 historical work orders as resolved cases into dev; validation report (counts, orphans, 10 spot searches)
  - Where: ingestion: ingest/pipeline.py (run once, result in reports/)
  - Done when: Report shows 0 orphans and the 10 spot searches return the right section
  - Why: The Copilot needs real knowledge loaded.
  - How (sub-tasks):
    1. Run the full pipeline on the corpus and the 300 historical work orders.
    2. Write a report: counts, orphans, 10 spot searches.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 154 (M5, Day 2)
  - After your own: 545
- **549** (1 SP, tier A) ACL and product tagging on every chunk (acl_role, product_id) + canary tokens in restricted bulletins
  - Where: ingestion: ingest/tagging
  - Done when: Leakage canary never appears in a customer-role search
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 543

### Day 7: Sun 13 Dec (Phase 3), 6 SP
- **393** (2 SP, tier A) knowledge-mcp server: search_documents, get_section, similar_work_orders, propose_kb_entry
  - Where: backend: app/modules/mcp/servers/knowledge
  - Done when: Uncertified token never receives restricted chunks
  - Why: The Copilot reads knowledge through one tool.
  - How (sub-tasks):
    1. Expose `search_documents`, `get_section`, `similar_work_orders`, `propose_kb_entry` as MCP tools over the retrieval code.
    2. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 162
- **523** (2 SP, tier A) Ingestion design: initial bulk run (parse, chunk, embed, upsert, idempotent ids) and continuous learning flow with the duplicate rule (fingerprint + semantic threshold)
  - Where: docs/ (design note in the ingestion repo)
  - Done when: Flow diagram + duplicate-rule decision table agreed with Fatema and Gauri
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **727** (2 SP, tier A) Backend upload API (admin and lead only): store file in Blob, register document, enqueue ingest_run job; status endpoint
  - Where: backend: app/modules/kb_admin + app/jobs (ingest_run)
  - Done when: Upload starts ingestion; status shows done or errors
  - Why: Admin and lead must be able to load documents without a developer.
  - How (sub-tasks):
    1. Add an upload endpoint (admin and lead only).
    2. Save the file in Blob.
    3. Register it in `kb.documents`.
    4. Queue an `ingest_run` job.
    5. Add a status endpoint.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 116 (M3, Day 2)
  - After your own: 545

### Day 8: Mon 14 Dec (Phase 3), 6 SP
- **522** (2 SP, tier B) Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL filter, RRF), top-8 to top-4, citations, confidence formula
  - Where: docs/ (design note)
  - Done when: One page per step with inputs, outputs and failure path
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **550** (2 SP, tier A) Query rewrite + embed query + same-SQL filter for active documents and role access (RLS as backstop)
  - Where: backend: app/modules/retrieval
  - Done when: A document deactivated in Postgres never reaches the answer
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 162, 166
- **560** (1 SP, tier B) Learn-from-closed-work-order trigger: Settle emits an event and a learn_case job picks it up (retries, dead-letter)
  - Where: backend: app/modules/learning
  - Done when: Closing a work order enqueues exactly one learn_case job
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 193 (M2, Day 4); needs 116 (M3, Day 2)
- **612** (1 SP, tier B) Design fast path: tier 1 exact + symptom match, tier 2 vector, gate, staleness, shadow comparison
  - Where: docs/ (one-page note in the repo)
  - Done when: Decision table for hit / miss / blocked
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 522

### Day 9: Tue 15 Dec (Phase 3), 6 SP
- **561** (2 SP, tier B) Resolved-case builder: structured summary (model, fault code, symptoms, root cause, fix steps, parts, hours) with personal data removed
  - Where: backend: app/modules/learning
  - Done when: Summary passes schema validation; no names, phones or emails in the text
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 560
- **562** (1 SP, tier B) Exact-duplicate check: fingerprint of model + fault code + root cause + fix; same fingerprint means the case is NOT ingested again
  - Where: backend: app/modules/learning
  - Done when: Second identical case is skipped; fingerprint stored with the existing entry
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 561
- **563** (2 SP, tier B) Semantic near-duplicate check: embed the case, search resolved cases of the same model + fault code; similarity at or above the threshold (default 0.92, admin-tunable)...
  - Where: backend: app/modules/learning
  - Done when: A reworded copy of an existing case is detected as duplicate
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 562, 165
- **564** (1 SP, tier B) Duplicate outcome: do not ingest; link the work order to the existing entry and raise its occurrence count. Novel outcome: create a candidate entry; automatic gates...
  - Where: backend: app/modules/learning
  - Done when: Duplicate leaves the index unchanged; novel case appears in the approvals queue
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 194 (M3, Day 8)
  - After your own: 563

### Day 10: Wed 16 Dec (Phase 3), 6 SP
- **547** (1 SP, tier B) Incremental re-ingest: only changed documents (content hash), single-document mode used by the KB admin re-ingest button
  - Where: ingestion: ingest/pipeline.py
  - Done when: Changed document re-indexed in under 1 min; unchanged documents skipped
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 545
- **630** (2 SP, tier B) Fast path tier 1: exact match (model + fault code, asset history) + symptom match + top 2 alternatives + success rate shown
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Wrong-fault-code case is not returned as the answer
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 612, 164
- **631** (2 SP, tier B) Fast path tier 2: one vector search over active (gate-passed) resolved cases only, threshold and gate (active, good record, no failure flag)
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Unapproved or failed cases never come back
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 630, 165
- **676** (1 SP, tier B) Acceptance criteria with the manager: measurable targets (diagnosis accuracy on the real-engineer set, auto-triage rate, safety refusals) and the demo scenarios
  - Where: docs/ (one-page note in the repo)
  - Done when: Targets and scenarios signed off
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 11: Thu 17 Dec (Phase 4), 6 SP
- **194b** (1 SP, tier C) Settle to ingestion path: publish a gate-passed KB entry: embed + insert into pgvector (kb.chunks) and register in kb.documents (backend continuous-ingestion pipeline)
  - Where: backend: app/modules/learning (publish) + app/providers
  - Done when: Approved entry is retrievable by hybrid search within 1 min; failure leaves the entry pending
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 194 (M3, Day 8)
  - After your own: 545
- **624** (2 SP, tier B) reflect_failure job (automated): LLM only formats the lesson from the engineer-supplied cause and fix; lesson without engineer facts is held, never published
  - Where: backend: app/jobs + app/modules/feedback
  - Done when: Lesson matches the engineer text; invented cause is rejected by the check
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 622 (M3, Day 10)
  - After your own: 561
- **625** (2 SP, tier B) Entry scoring: success / failure counts, caution flag after 1 attributed failure, demotion only after repeated failures, confidence penalty
  - Where: backend: app/modules/feedback
  - Done when: One failure never demotes a good fix
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 620 (M2, Day 9)
  - After your own: 624
- **628** (1 SP, tier B) Retrieval returns worked AND failed cases and exposes an "already tried" block to the graphs
  - Where: backend: app/modules/retrieval
  - Done when: Failed entry appears with its failure note
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 625, 164

### Day 12: Fri 18 Dec (Phase 4), 6 SP
- **600** (2 SP, tier B) Ingestion repo packaging: Python package + ingest_run entry point; CI test and publish; the job runs on the app server when started from the upload page or a command
  - Where: ingestion: ingest/cli.py + .github/workflows
  - Done when: Merge to main builds the job; a manual run starts from the portal or CLI
  - Why: Ingestion runs from the upload page. It needs to be a packaged job.
  - How (sub-tasks):
    1. Make `ingest_run` an entry point.
    2. CI tests it and publishes the package.
    3. The worker starts it when an upload job arrives.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 101 (M5, Day 1)
  - After your own: 540
- **632** (2 SP, tier B) Staleness: cases store source document versions; a changed document marks them stale; automatic re-validation job
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Updated bulletin makes dependent cases stale within one run
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 631, 547
- **633** (2 SP, tier B) Shadow mode: run full RAG in the background for fast-path hits, compare and log disagreement and timings
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Disagreement rate and latency visible per tier
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 631, 162

### Day 13: Sat 19 Dec (Phase 4), 6 SP
- **548** (2 SP, tier B) Ingestion tests: parser and chunker unit tests, idempotency (run twice, no change), Fake vs Azure parity
  - Where: ingestion: tests/
  - Done when: Tests run in the ingestion repo CI and pass
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 545
- **601** (1 SP, tier B) Run the initial bulk ingestion on the deployed environment and smoke-test retrieval
  - Where: ingestion: jobs/ + Azure (record result in SSOT)
  - Done when: Deployed API answers 5 sample questions with citations
  - Why: Prove the deployed system answers from the loaded knowledge.
  - How (sub-tasks):
    1. Run the bulk ingestion on the server.
    2. Ask 5 sample questions.
    3. Check each answer has citations.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 600, 546
- **672** (1 SP, tier C) Contract tests: kb.chunks table contract and chunk id checked in both the ingestion and backend CI
  - Where: backend: .github/workflows + infra/
  - Done when: Schema change fails the other repo build
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 524, 545
- **698** (2 SP, tier B) Dynamic catalogue and taxonomy: fault codes, products and safety tags read from the database; ingestion registers new ones; no code deploy
  - Where: ingestion: ingest/store + backend: app/modules/core (catalogue tables)
  - Done when: New fault code appears in retrieval and vision checks after ingestion only
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 690 (M2, Day 1)
  - After your own: 545

### Day 14: Sun 20 Dec (Phase 4), 5 SP
- **163** (1 SP, tier B) Section viewer API (ACL-checked) behind citation chips
  - Where: backend: app/modules/retrieval + app/api/v1
  - Done when: Forbidden section → 404 (not 403) to avoid existence leak
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 162
- **565** (2 SP, tier B) Recurring-issue recommendation: Triage and Copilot use the matching resolved case (fix, parts, occurrence count) when the same issue comes again
  - Where: backend: app/modules/agents + app/modules/retrieval
  - Done when: Second ticket with the same fault shows the earlier fix as a cited recommendation
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 564, 164
- **643** (2 SP, tier B) Index gate-passed image cases (caption + text embedding, doc_type image_case) and similar-case lookup by photo description
  - Where: backend: app/modules/images + app/modules/learning
  - Done when: Lookup returns earlier cases with photos
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 641 (M5, Day 10)
  - After your own: 194b

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 182, they need 393, they need 625, they need 632, they need 633, they need 676 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 162, they need 166, they need 183, they need 184, they need 545, they need 628 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 545, they need 563, they need 564, they need 612, they need 720, they need 721 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 162, they need 564, they need 565, they need 632, they need 633, they need 727 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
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

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Sat 12 Dec) and 2 (Wed 16 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

## 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the backend repo and the ingestion repo.
2. Follow README steps 1 to 6. Ask M1 privately for the `.env` values.
3. Run the tests. All pass.
4. Start the API. Open `/health`. Call the dev login for your role.
5. Run your module's Fake-adapter test.
6. **Do not run any migration.** Tables already exist. Migrations follow Part 3.4.
7. Post `READY` or `BLOCKED <why>` in the channel.

## 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

## Stretch tasks (not scheduled; do them only if you finish early)
- 231 (2 SP) Architecture diagram + decision records (ADRs): as-built update after Phase 1
- 585 (1 SP) Bug triage and fixes before Phase 1 demo (own area)
- 703 (2 SP) Outcome monitor and circuit breaker: per-lesson repeat-fault and failure rates; automatic disable and...

## 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.
