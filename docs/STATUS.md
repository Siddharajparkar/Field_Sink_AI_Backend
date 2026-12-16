# STATUS: what is built, what is not (16 Dec 2026)

Read this first if you ask "where are we?". It is written for a beginner. Source of truth for task statuses: `team/SSOT.md`.

## 1. The words
| Word | Meaning here |
|---|---|
| **Done** | Merged to `main`, and checked on the real environment. |
| **In Review** | The code is written and its tests pass on a laptop. It is not merged yet, and nothing has run on Azure. |
| **In Progress** | Part of the work exists. |
| **To Do** | Not started. |
| **Fake** | A stand-in used in tests (a fake model, a fake database vector). Fake answers prove the code path works, not that Azure works. |

## 2. Numbers (all 238 tasks)
Done 9 | In Review 42 | In Progress 19 | To Do 168.
No task is "Done" because of this work: everything built in the 16 Dec session is **In Review** until you merge it and run the checks in `docs/AZURE_CONNECT.md`.

## 3. What works today (local, tested with a real PostgreSQL)
1. **Login and roles** (customer, engineer, lead, admin). Customer: registered phone and email. Staff: email and password. Refresh cookie. Dev-login for development only.
2. **Ticket life** with the 12 states of `spec/states.yaml`: create, triage, cost routing (under the threshold goes to an engineer, at or over goes to the lead), approval, engineer choice (valid certificate, fewest jobs, nearest depot), offer with a timeout (second and third engineer, then the lead), start job, notes, draft and confirm log, request review, customer review (fixed yes closes, no reopens), no review in time closes flagged, "fix did not work" report, timeline, lead board.
3. **In-app notices:** approval needed, escalation, job assigned, ticket done, review requested.
4. **Webhook** `POST /api/v1/webhooks/ticket-created` (signed, queues the triage job).
5. **Knowledge:** documents, sections with access checks, hybrid search (words + meaning) in one SQL, uploads, ingestion runs.
6. **Ingestion command** `ingest run`: reads the corpus, parses, chunks, tags (access role, canary), embeds, writes to the database, skips unchanged documents, reloads when a label changes.
7. **Hardening:** security headers, no API docs and no stack traces in production, refuses to start in production with any Fake adapter, secrets only in environment variables, row-level security.

## 4. What does NOT work yet (be honest with yourself)
| Gap | Why | Task numbers |
|---|---|---|
| Customer chat does not create tickets; chat and Copilot answers are fixed text | The Intake and Copilot graphs need a real model and prompts | 311, 312, 313, 185, 186, 187, 181, 184, 182 |
| Triage graph (read the fault, find the asset, estimate, priority) | Needs a real model and the estimate checker | 172, 173, 175, 725, 527, 581 |
| Estimates and cost come from the caller, not from a model | Same | 175, 725 |
| Visit pack is a fixed example | Needs the Copilot retrieval wired to a work order | 172 |
| Availability calendar, candidate scoring beyond the simple rule | Not built | 321, 322 |
| Outbox with 60-second grace and undo notices | Not built | 118b |
| Prompt store, data-driven graph wiring | Not built | 692, 693 |
| Evaluation sets and red-team prompts | Need a real model to score | 157, 222, 666, 668, 680 |
| Real Azure calls | Never run from here. You run the smoke tests | 166 (adapters exist, untested on Azure) |
| Hosted database | Deepali's task 101 | 101, 546, 601 |
| Idempotency-Key on every write | Gauri's task 123 | 123 |
| Mock service system API | Gauri's task 122 | 122 |
| Frontend | Priyanshu | all M4 tasks |

## 5. Open work by person
### M1 Siddharaj (not Done)
| Task | What | Status |
|---|---|---|
| 524 | Split the repo skeleton into three repos (frontend, backend, ingestion); CODEOWNERS... | To Do |
| 540 | Ingestion repo bootstrap: package layout, config, CLI (ingest run), lint + test CI, Fak... | In Review |
| 541 | Source loader: read corpus from Blob / local folder, manifest per document (doc_id... | In Review |
| 542 | Parser: PDF to sections with section_ref (headings + page), keeps tables and warning boxes | In Review |
| 720 | pgvector migration: extension, kb.chunks (text, vector, tsvector, ACL columns), HNSW +... | In Review |
| 721 | RLS design note: DB roles (app, agent, worker, ingest, migrator), per-transaction... | In Review |
| 165 | Ingestion repo: VectorStore interface + pgvector store (kb.chunks) + FakeVectorStore... | In Review |
| 543 | Chunker (~400 tokens, 15 % overlap) with metadata (doc, section, product, ACL) | In Review |
| 544 | Embedder step: batches of 16 via the Embedder interface, retry with backoff, Fake... | In Review |
| 162 | Hybrid retrieval in PostgreSQL: one SQL for full-text rank + pgvector rank + ACL filter... | In Review |
| 164 | Similar-WO search in backend retrieval: fault code + model match in SQL, plus resolved... | In Progress |
| 545 | Upserter: id doc:section:chunk, content-hash idempotent, remove stale chunks, register... | In Review |
| 182 | Copilot vision_extract for error-screen / label photos (attachment_id) | In Progress |
| 183 | Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency + no-reliable-source | In Review |
| 184 | Copilot cited_answer with [S#] citations + verifier + canary scan | In Progress |
| 166 | Provider adapters (LLM, Embedder, VectorStore, Guard, Mailer, Blob) for Foundry + 10 s... | In Review |
| 546 | Initial bulk ingestion of the full corpus plus the 300 historical work orders as resolv... | To Do |
| 549 | ACL and product tagging on every chunk (acl_role, product_id) + canary tokens in... | In Review |
| 393 | knowledge-mcp server: search_documents, get_section, similar_work_orders, propose_kb_entry | In Review |
| 523 | Ingestion design: initial bulk run (parse, chunk, embed, upsert, idempotent ids) and... | In Progress |
| 727 | Backend upload API (admin and lead only): store file in Blob, register document, enqueu... | In Review |
| 522 | Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL filter, RRF)... | In Review |
| 550 | Query rewrite + embed query + same-SQL filter for active documents and role access (RLS... | In Review |
| 560 | Learn-from-closed-work-order trigger: Settle emits an event and a learn_case job picks ... | In Progress |
| 612 | Design fast path: tier 1 exact + symptom match, tier 2 vector, gate, staleness, shadow... | In Review |
| 561 | Resolved-case builder: structured summary (model, fault code, symptoms, root cause, fix... | In Review |
| 562 | Exact-duplicate check: fingerprint of model + fault code + root cause + fix; same... | In Review |
| 563 | Semantic near-duplicate check: embed the case, search resolved cases of the same model ... | In Progress |
| 564 | Duplicate outcome: do not ingest; link the work order to the existing entry and raise i... | In Review |
| 547 | Incremental re-ingest: only changed documents (content hash), single-document mode used... | In Review |
| 630 | Fast path tier 1: exact match (model + fault code, asset history) + symptom match + top... | In Review |
| 631 | Fast path tier 2: one vector search over active (gate-passed) resolved cases only... | In Review |
| 676 | Acceptance criteria with the manager: measurable targets (diagnosis accuracy on the... | To Do |
| 194b | Settle to ingestion path: publish a gate-passed KB entry: embed + insert into pgvector... | In Progress |
| 624 | reflect_failure job (automated): LLM only formats the lesson from the engineer-supplied... | In Review |
| 625 | Entry scoring: success / failure counts, caution flag after 1 attributed failure... | In Review |
| 628 | Retrieval returns worked AND failed cases and exposes an "already tried" block to the... | In Review |
| 600 | Ingestion repo packaging: Python package + ingest_run entry point; CI test and publish... | In Review |
| 632 | Staleness: cases store source document versions; a changed document marks them stale... | In Review |
| 633 | Shadow mode: run full RAG in the background for fast-path hits, compare and log... | In Review |
| 548 | Ingestion tests: parser and chunker unit tests, idempotency (run twice, no change), Fak... | In Review |
| 601 | Run the initial bulk ingestion on the deployed environment and smoke-test retrieval | To Do |
| 672 | Contract tests: kb.chunks table contract and chunk id checked in both the ingestion and... | In Review |
| 698 | Dynamic catalogue and taxonomy: fault codes, products and safety tags read from the... | In Progress |
| 163 | Section viewer API (ACL-checked) behind citation chips | In Review |
| 565 | Recurring-issue recommendation: Triage and Copilot use the matching resolved case (fix... | In Progress |
| 643 | Index gate-passed image cases (caption + text embedding, doc_type image_case) and... | In Progress |

### M3 Fatema (not Done)
| Task | What | Status |
|---|---|---|
| 114 | RBAC dependency (customer, engineer, lead, admin) + cert lookup + admin user/cert APIs | In Review |
| 117 | Notifications table + SSE stream + “ticket done / approval needed / escalation” events | In Progress |
| 185 | Engineer Copilot API: SSE endpoint, ticket scope check, session persistence | To Do |
| 191 | structure_notes + draft_visit_log | In Progress |
| 192 | engineer_review interrupt + confirm API (edit before close) | In Review |
| 124 | ticket.created webhook (HMAC-signed) → api receiver → enqueue triage job | In Progress |
| 172 | Nodes: load_context, extract_signals (vision), parallel retrieval fan-out | To Do |
| 725 | Estimate and priority node: model builds the estimate with working using tools +... | To Do |
| 155 | Corpus: hand over the existing manuals, SOPs and bulletins to M1 (ingestion corpus... | To Do |
| 175 | Estimate checker: Pydantic format check + Python maths and facts check (sums, prices... | To Do |
| 176 | assign_engineer rule (skill, cert, depot distance, load) | In Review |
| 170 | spec/states.yaml + transition engine + property tests (no dead ends, all reachable) | In Review |
| 177 | threshold_router → create WO or draft + approval row via repository stub (real API wire... | In Review |
| 178 | End-to-end: webhook → job → graph → WO on deployed dev | To Do |
| 181 | Copilot safety_guard (Content Safety + rules + mini classifier) → refuse + escalation +... | To Do |
| 173 | diagnose + validate_evidence (structured output, ≤ 2 retries, needs_review path) | To Do |
| 175b | Shared policy module: priority with customer safety flag, approval due times, computed... | In Progress |
| 176b | Approval timers: due by priority, CRITICAL fast lane, escalation chain | In Review |
| 118 | Ticket 360 timeline API: ticket_events + agent_steps + chat + audit merged by trace_id | In Progress |
| 187 | action_proposals + confirm endpoint (Copilot proposes start visit / open Finish wizard ... | To Do |
| 301 | Customer login with the registered phone number + email (matched to admin-registered... | To Do |
| 157 | Eval sets: 40 on-site Q&A with gold sections, 30 leakage, 25 unsafe + 15 benign-safety... | To Do |
| 186 | Copilot job intents: route_intent, list_my_jobs / get_ticket / get_work_order / visit... | To Do |
| 194 | Settle: a closed work order creates a CANDIDATE KB entry. Automatic gates decide (no le... | To Do |
| 610 | Design self-healing: failure signals, attribution rule (count a failure only if the... | To Do |
| 118b | Outbox with 60 s grace + correction notices on undo | To Do |
| 222 | Runners: Q&A + citation correctness, leakage, unsafe refusal + false-refusal | To Do |
| 321 | Engineer availability calendar API (slots, leave) | To Do |
| 665 | High-voltage safety: tag critical procedures in the corpus; Copilot shows the official... | To Do |
| 322 | Candidate filter + scoring engine | To Do |
| 394 | [Optional, cut first] MCP Toolbox: read-only tools.yaml, read-only role, safe views... | To Do |
| 622 | Failure capture API: engineer "fix did not work" with required fields (followed the... | In Review |
| 669 | Language detect + reply in the same language (English, Hindi, Marathi) in Intake and... | To Do |
| 527 | LangGraph design: Triage, Intake, Copilot, Finish / Settle - state, nodes, interrupts... | To Do |
| 634 | Wire fast path into Triage and Copilot: show as a suggestion with stats, never auto-apply | To Do |
| 692 | Versioned prompt store with variants (A/B) and a loader used by every graph; prompts... | To Do |
| 693 | Data-driven graph wiring: tool allow-lists, routing rules and the state machine loaded... | To Do |
| 420 | [Phase 2] Open-source fallbacks: Ollama LLM + embedder, Llama Guard (pgvector already... | To Do |
| 606 | Release config for the graphs: checkpointer tables migrated, MCP allow-lists and prompt... | To Do |
| 621 | record_recommendation: save which KB entry, which tier and which fix was shown, for eve... | To Do |
| 629 | Triage and Copilot prompts use "already tried, did not work" and propose a refined fix | To Do |
| 323 | Offers: accept / reject with reason, 30-min timeout, reassign, escalate after 3 | In Review |
| 581 | Graph tests with Fake LLM: Triage, Finish / Settle paths, interrupts and retries | To Do |
| 666 | Auto-generate 100+ unsafe, jailbreak and high-voltage prompts from a taxonomy; red-team... | To Do |
| 341 | In-app notifications and alerts only (no email, no SMS); manager "job done" alerts | To Do |
| 668 | Multilingual eval set (Hindi, Marathi, Hinglish) and checks | To Do |
| 680 | Self-healing simulation: scripted failed fix leads to a lesson, probation, and a... | To Do |

### Others (not started or in flight)
M2 Gauri: 48 open. M4 Priyanshu: 46 open. M5 Deepali: 41 open. See `team/SSOT.md`.

## 6. Test counts
Backend on Python 3.12: about 735 tests pass (database tests included). On Python 3.13 the database tests skip. Ingestion: 137 pass, 5 skip (paid or real corpus). Smoke tests (`tests/smoke`) skip unless `AZURE_SMOKE=1`.
