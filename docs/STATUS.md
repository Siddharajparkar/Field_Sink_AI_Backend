# STATUS (28 December 2026)

"Works" means tested: the automatic tests pass (see [TESTING.md](TESTING.md)) and the flows were run on a laptop with the
real Azure chat model, embeddings, Content Safety and Vision, on a local database.

## Works
| Area | What |
|---|---|
| Setup | One command, safe to repeat: database, logins, migrations 0001-0020, data, settings, backfills, documents, start. Same preparation on the VM (`first-setup`, `deploy`) |
| Sign-in | Email or phone and a password for every role; optional passkey step; one session per browser tab |
| Intake (SERVA) | Chat collects the details, photo upload, creates the ticket and records who raised it |
| Triage | Fault by code, title, search or model; estimate with the calculator tools; checker; priority; safety check |
| Routing and assignment | Under the cost limit a work order and an offer (first come first served, or ranked); at or over it, lead approval; no answer in time (1 h critical, 24 h others) offers to another engineer; reassignment by the engineer or the lead |
| Engineer | Offers, jobs, calendar, FIXORA with sources, visit pack with repair time, set-up and travel, visit log, review request, "Fixed before" with the engineer's name |
| Close | Customer review; stock, parts and repair history updated; "not fixed" reopens as a new work order (up to 2 rounds) |
| Learning | Candidate case, evidence and safety gates, probation, lead approval, attribution of outcomes (proven on real Azure) |
| Learning refresh | Rolling 120-day window: recent confirmed fixes first, older fixes kept and marked replaced when a newer one exists; daily `learning_refresh` job, off by default (proven on real Azure: queued 16 jobs, replaced 1 fix, a second run changed nothing) |
| MCP | `sms`, `knowledge`, `calculator`, `toolbox` servers match their contracts; agents call them in-process |
| Lead | Board by state (Allocation in progress = offered, nobody accepted), approvals, people, documents, settings, metrics, audit |
| Screens | Person, company and site on every ticket; minimal customer Activity; engineer Activity without offer round-trips |
| Retention | 3 months |

## Open
| Item | Note |
|---|---|
| Migration 0020 on the shared Azure database | needs a backup first |
| Search over the full corpus with real embeddings | real-Azure runs used an empty corpus; the first full embedding takes about 25 minutes |
| The three optional adapters (email, service system, AI Search) | written, tested with fakes only |
| Passkeys on real Windows Hello or a phone | not tested |
| Nightly regression of learned cases | not built |
| Language mirroring in chat; duplicate tickets by meaning | need a model |

Out of scope by decision D-131: offline app, load testing, nightly jobs, site contacts.
Records of the team's work: `team/` and `docs/plan/`.
