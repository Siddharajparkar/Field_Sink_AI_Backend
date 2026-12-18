# FieldServe AI: end-to-end task status, 15 Dec 2026

**Deadline:** 20 Dec 2026 (5 days). **Checked:** backend `main` 4d69f95, ingestion `main` e5c7753, frontend `main`
b270d12, all remote branches, and the task tracker `team/SSOT.md` (238 tasks, 453 story points).

## 1. Summary

| Measure | Tasks | Story points | Share of points |
|---|---|---|---|
| **Verified complete** | 9 | 17 | **3.8%** |
| Built and in `main`, awaiting review | 30 | 57 | 12.6% |
| **Built in total** | **39** | **74** | **16.3%** |
| Partly built | 14 | 26 | 5.7% |
| Not started (or not on GitHub) | 185 | 353 | 77.9% |
| **Total** | **238** | **453** | 100% |

**Development completion is about 16%** (about 19% if partly built work counts as half).
**Remaining:** 229 of 238 tasks are not verified complete; 199 are not yet built.

How each status was decided:
- **Verified complete:** code in `main`, tests pass, and the task's "done when" line was checked.
- **Built, awaiting review:** code in `main` and tests pass, but not checked task by task and no review recorded.
- **Partly built:** some of the task exists.

Test results today: backend 698 passed, 4 skipped; ingestion 103 passed, 1 skipped; lint clean.
Frontend tests were not run.

## 2. Where GitHub differs from the reported status

| Reported | What GitHub shows |
|---|---|
| Priyanshu completed the entire frontend | **Not on GitHub.** The frontend repo has one commit (30 Nov, the starting base, by Siddharaj). The customer, engineer, lead and admin screens each say "empty screen". No commit by Priyanshu was found in any of the three repos. |
| Gauri completed 690, 691, 121, 122, 123 | **Not confirmed.** The branch is not merged, its unit tests fail, and it does not contain the mock service code. Its own report says 0 tasks are fully tested. |
| Deepali completed 151, 152, 153, 154, 156, 171 | **Confirmed**, plus task 401 (image upload). The tracker lists 171 under Fatima; Deepali wrote the code. |
| Fatima (Fatema in the repo) | 157a and 116 complete; 114 built with a limit; 117 partly built. |

The frontend base is also behind the backend: its login screen still asks for a one-time code, which the backend
removed.

The frontend or Gauri's work may exist on their own laptops. Ask them to push it, then check again.
The tracker is also out of date: several rows here differ from its status column.

## 3. Member-wise status

| Member | Assigned | Complete | Built | Partly | Not started | Points built / total |
|---|---|---|---|---|---|---|
| Siddharaj (M1, lead) | 47 | 0 | 28 | 10 | 9 | 52 / 83 (63%) |
| Gauri (M2) | 48 | 0 | 1* | 3* | 44 | 3 / 90 (3%) |
| Fatima (M3) | 50 | 3 | 1 | 1 | 45 | 7 / 96 (7%) |
| Priyanshu (M4) | 46 | 0 | 0 | 0 | 46 | 0 / 94 (0%) |
| Deepali (M5) | 47 | 6 | 0 | 0 | 41 | 12 / 90 (13%) |
| **Total** | **238** | **9** | **30** | **14** | **185** | **74 / 453 (16%)** |

\* Gauri's task numbers, but the code in `main` was written by others (see below).

### Deepali: 6 complete
| Task | What was delivered | Evidence |
|---|---|---|
| 151 | Product catalogue: 8 models, 115 fault codes, 168 parts | `fixtures/seed/catalogue.json`, seed tests |
| 152 | 30 sites, 120 assets, 120 contracts, 3 depots | `installed_base.json` |
| 153 | 17 engineers, skills, demo users for all roles | `engineers.json` |
| 154 | 300 past work orders | `work_orders_history.json` |
| 156 | 60 labelled tickets and 10 error-screen photos | `tickets_labelled.json`, `eval/` |
| 401 | Image upload: content check, conversion to JPEG, hidden photo data removed | `app/modules/images`, tests |

171 (agent step tracing) is also hers in Git, counted once under Fatima, its tracker owner.

### Fatima: commits d9065f4 to c91eabb on `feature/FSA-157a-116-safety-seed-job-queue`, merged
| Task | Status | Notes |
|---|---|---|
| 157a | Complete | 10 unsafe and 5 safe prompts |
| 116 | Complete | Job queue; two workers cannot take the same job; dead-letter. Retry values are not set yet |
| 171 | Complete | Code by Deepali (see above) |
| 114 | Built | Role checks and admin APIs; users and certificates are still kept in memory, not the database |
| 117 | Partly | Notification list and live stream work, but are kept in memory, and no other code raises the events |

### Gauri: branch `feature/M2-tasks-121-122-123-690-691` (commit 2409247)
The commit adds 25 files: 5 Python files, 2 database migrations and 18 report or manifest files.

| Task | Status | What exists |
|---|---|---|
| 121 schema and seed loader | Built in `main` | Schema (Siddharaj) and loader (Deepali) pass the seed tests. Nothing of it comes from the branch |
| 122 mock service API | **Not started** | The router is an empty placeholder, in `main` and in the branch |
| 123 approval threshold | Partly | A check exists in the message-tool server in `main`; no REST refusal (409) |
| 690 configuration service | Partly | Built in the starting base by Siddharaj; no command-line tool |
| 691 values into configuration | Partly | Keys exist, but 16 entries in the registry still say TODO |

> **Task 121, additional detail:** _to be added by Siddharaj._

The branch fails on an error that comes from its old starting point, and its migration numbers 0002 and 0003
clash with `main`. It should be rebuilt on the current `main`, with the missing code added.

### Siddharaj (my contributions)
- **Built, awaiting review (28):** 540 to 544, 549 (ingestion); 162, 163, 165, 166, 183, 393, 522, 550, 720, 721,
  727 (search, providers, database security); 561, 562, 564, 612, 624, 625, 628, 630 to 633 (learning loop).
- **Partly built (10):** 164, 182, 184, 194b, 545, 560, 563, 565, 643, 698.
- **Not started (9):** 524, 523, 546, 547, 548, 600, 601, 672, 676. (The three repos of 524 exist, but the tracker
  still shows it as open.)
- **Outside the task list:** starting base of the three repos, merging the team's branches into `main`, and the
  team logs.

## 4. Diagram

```mermaid
flowchart LR
  subgraph ING["Ingestion"]
    A[Read and parse<br/>BUILT] --> B[Chunk and tag<br/>BUILT] --> C[Embed<br/>BUILT] --> D[Save to database<br/>PENDING]
  end
  D --> E[(Knowledge base<br/>tables BUILT, not loaded)]
  subgraph BE["Backend"]
    E --> F[Search and citations<br/>BUILT]
    F --> G[Copilot<br/>PARTLY]
    H[Login and roles<br/>PARTLY] --> I[Tickets, approvals,<br/>assignment<br/>MOSTLY PENDING]
    J[Service system API<br/>PENDING] --> I
    I --> K[Learning loop<br/>PARTLY]
  end
  L[Screens: customer, engineer,<br/>lead, admin<br/>PENDING] --> H
  M[Azure hosting<br/>PENDING] --> E
  classDef done fill:#c8e6c9,stroke:#2e7d32,color:#000
  classDef part fill:#fff3c4,stroke:#b58900,color:#000
  classDef todo fill:#ffcdd2,stroke:#c62828,color:#000
  class A,B,C,F done
  class E,G,H,I,K part
  class D,J,L,M todo
```

```text
Built story points (of each member's total)
Siddharaj  [#############.......]  63%
Deepali    [###.................]  13%
Fatima     [#...................]   7%
Gauri      [#...................]   3%
Priyanshu  [....................]   0%
Project    [###.................]  16%
```

## 5. Developed and pending

| Area | Developed | Pending |
|---|---|---|
| Ingestion | Parser, chunker, access tags, embedding step (2,404 chunks in a dry run) | Database loading, re-runs, packaging, full load |
| Knowledge search | Database with vector search, row-level security, hybrid search, citations API | Loaded data, real models |
| Agents | Tracing, Copilot fix path, learning loop parts | Customer intake, triage, finish and settle |
| Core workflow | Job queue, role checks, configuration service | Service system API, tool gateway, approvals, assignment |
| Frontend | Project base and login screen | All working screens |
| Data and testing | Seed data, safety prompts, automated tests | Evaluation runs, load and security tests |
| Deployment | Lint and test pipeline files | Azure resources (task 101), hosting, release |

## 6. Risk and next steps

**The full scope will not fit in the 5 days left.** About 379 points are not built, against 74 built so far.
Priority A alone still has 60 of its 93 tasks not started and 8 partly built.

1. Today: ask Priyanshu and Gauri to push all their work, then re-check this report.
2. Agree the smallest demo path (report a fault, get a ticket, cited answer, finish, review) and cut the rest.
3. Get the Azure database and models, then finish tasks 545 and 546 so search has real content.
4. Have someone else review the 30 built tasks, and update the tracker.

## 7. Abbreviations

The project documents do not spell out **FSA** or use **TS** as a named term; the meanings below for those two are
the likely readings, so confirm them.

| Term | Full form | Meaning here |
|---|---|---|
| FSA | FieldServe AI (likely) | Prefix for task numbers in branches and commits, for example FSA-151 |
| TS | TypeScript (likely) | Language of the frontend (`.ts`, `.tsx` files) |
| M1 to M5 | Member 1 to 5 | Siddharaj, Gauri, Fatima, Priyanshu, Deepali |
| SP | Story points | Size of a task |
| SSOT | Single Source of Truth | The task tracker, `team/SSOT.md` |
| C1 to C9 | Contracts 1 to 9 | Agreed interfaces, for example C1 the API and C2 the knowledge table |
| D-, CL-, BD- | Decision, change log, backend item | Numbered entries in the team logs |
| AI, LLM | Artificial Intelligence, Large Language Model | The models used |
| RAG | Retrieval-Augmented Generation | Answering from searched documents |
| RRF, HNSW, GIN, BM25 | Reciprocal Rank Fusion, Hierarchical Navigable Small World, Generalized Inverted Index, Best Matching 25 | Search ranking and indexes |
| KB | Knowledge Base | Searchable document store |
| SOP | Standard Operating Procedure | A work procedure document |
| MCP | Model Context Protocol | How agents call tools |
| API, REST | Application Programming Interface, Representational State Transfer | How programs talk to the backend |
| SSE | Server-Sent Events | Live updates to the browser |
| RBAC, RLS, ACL | Role-Based Access Control, Row-Level Security, Access Control List | Who may see or do what |
| JWT, SSO, OTP | JSON Web Token, Single Sign-On, One-Time Password | Sign-in (one-time codes were removed) |
| SHA, HMAC | Secure Hash Algorithm, Hash-based Message Authentication Code | Fingerprints and signatures |
| SMS | Service Management System (in "mock SMS API"; confirm) | The customer's service records system, not text messages |
| WO, SLA | Work Order, Service Level Agreement | A job, and its promised response time |
| BOM | Bill of Materials | Parts list |
| CI, CD, PR | Continuous Integration, Continuous Delivery, Pull Request | Automated checks, deployment, change review |
| PWA, UI, UX | Progressive Web App, User Interface, User Experience | Frontend terms |
| EXIF, HEIC, JPEG | Exchangeable Image File Format, High Efficiency Image Container, Joint Photographic Experts Group | Photo data and formats |
| PII | Personally Identifiable Information | Personal data |
| OWASP, ASVS | Open Worldwide Application Security Project, Application Security Verification Standard | Security checklist |
| SQL, DB, VM, SDK | Structured Query Language, Database, Virtual Machine, Software Development Kit | General terms |
| CLI, CORS, TPM | Command-Line Interface, Cross-Origin Resource Sharing, Tokens Per Minute | General terms |
| MVP | Minimum Viable Product | Smallest version worth demonstrating |
