# FieldServe AI: documentation (backend repository)

Current as of 28 December 2026 (API contract 2.2.0, migrations up to 0020). Read in this order.

| # | Document | Read it to |
|---|---|---|
| 1 | [SETUP.md](SETUP.md) | install, start, re-run and update the codebase (laptop and VM) |
| 2 | [CONNECTIVITY.md](CONNECTIVITY.md) | connect the real Azure services, Key Vault, costs, what breaks |
| 3 | [ARCHITECTURE.md](ARCHITECTURE.md) | understand the parts: modules, agents, ports, data, security |
| 4 | [END_TO_END_WORKFLOW.md](END_TO_END_WORKFLOW.md) | follow one ticket from chat to learning, and what each role sees |
| 5 | [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md) | build or change a screen against the API |
| 6 | [TESTING.md](TESTING.md) | run every test and the real-Azure checks |
| 7 | [HOSTING.md](HOSTING.md) | run it on one Azure VM |
| 8 | [STATUS.md](STATUS.md) | what works, what is open |

Design notes that stay valid: [RLS.md](RLS.md) (row-level security), [PRIVACY.md](PRIVACY.md),
[RETRIEVAL_DESIGN.md](RETRIEVAL_DESIGN.md) (search and RAG), [FASTPATH.md](FASTPATH.md) (proven earlier fixes),
[SERVICE_SYSTEM.md](SERVICE_SYSTEM.md) (the port to the company's service software), [EVALUATION.md](EVALUATION.md)
(answer quality checks), [FOUNDATION.md](FOUNDATION.md) (who may edit the foundation folders).
History: `team/` (decisions, contract log, change log) and `docs/plan/` (the original team plan and guides). These are
records; when they disagree with this folder, this folder is right.

Other places: [../README.md](../README.md) (overview), `contracts/openapi/fieldserve.v1.yaml` (the API contract),
`config/registry.yaml` (every setting, with its default and owner), `spec/states.yaml` (ticket states).
