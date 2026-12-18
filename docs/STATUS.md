# STATUS (17 Dec 2026)

"Works" means it passed tests on a laptop with a real PostgreSQL and the fake model. Nothing has run on Azure.
Task statuses of the team tracker are in `team/SSOT.md`; this page describes the software.

## Works
| Area | What |
|---|---|
| Setup | One command: database, logins, migrations, data, knowledge, start; safe to rerun |
| Sign-in | Customer by phone and email, staff by password, refresh tokens, roles, row-level security |
| Intake | Chat collects the details and creates the ticket; photo upload |
| Triage | Fault by code, title, knowledge search or model; estimate and checker; priority |
| Routing | Under the limit: work order and offer. At or over: lead approval. Undecided: lead sends it |
| Assignment | Valid certificate, not off today, fewest open jobs, nearest depot |
| Engineer | Offers, jobs, Copilot with citations and proposed actions, notes, visit log, review request |
| Close | Customer review; stock, parts and repair history updated |
| Learning | Candidate case, evidence and safety gates, probation then active, attribution of outcomes |
| Lead | Board with assigned engineer, approvals, people, documents, settings, metrics, audit |
| Safety of writes | Tool Gateway checks; repeat-request keys kept in the database |
| Ingestion | PDFs into the knowledge base, from the backend start or by hand |

## Remaining, without Azure
| Item | Note |
|---|---|
| Fuller Copilot answer flow (`fix_path.py`: photo reading, source check, answer verification) | built, not connected to the live Copilot |
| Certified engineers reading restricted documents | restricted documents are lead-only today |
| Nightly regression of learned cases | not built |
| Separate "load context" and "extract signals" steps in Triage | done inside the service, not as graph steps |
| Language mirroring in chat; duplicate tickets by meaning | need a model |
| Unused tables | consents, sign-offs, policy rules, location access log, evaluation runs, prompts, ingestion error view |
| Fixture code for running without a database | unreachable in the running app, still used by tests |
| Test on a real phone | not done |

## Also open (from the team guides)
| Item | Tasks |
|---|---|
| Safety check refuses only 2 of 10 unsafe test prompts, including none for bypassing safety devices | 181, 665 |
| Consent, erasure, retention, log redaction | 655, 656, 343 |
| Fast path and image cases not connected | 630-634, 643, 644 |
| Policy engine, cost guard | 626, 670 |
| Photo proof checks | 641, 642 |
| Evaluation sets, harness, acceptance report | 157, 221, 222, 677 |

Out of scope by decision D-131: offline app, load, security and phone testing, nightly jobs, site contacts.

## Remaining: Azure
See [AZURE_CONNECT.md](AZURE_CONNECT.md). Hosted database, chat model, embeddings, content safety, blob storage,
hosting. The notifier and service-system Azure adapters are not written.
