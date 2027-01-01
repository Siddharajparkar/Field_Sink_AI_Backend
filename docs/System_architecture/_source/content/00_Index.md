# Index: FieldServe AI System Architecture Documentation

## 1. What this set is
A set of PDFs that explain the whole FieldServe AI codebase (frontend, backend and ingestion repositories) in simple language, based only on the code. A new person who reads them in the order below can understand every component. Where something is not in the code, the text says **Not found in code**. Where something could not be confirmed, it says so. No secret value appears anywhere: only variable names with placeholders.

## 2. How the files are named
`NN_Name.pdf` is one document. A long document is split into `NN_Name_Part1.pdf`, `_Part2.pdf` and so on so that each PDF is at most 5 A4 pages and the text keeps its size. Read the parts in order. `03a` follows `03`.

## 3. Reading order and what each file covers
| Order | File(s) | What it covers |
|---|---|---|
| 1 | `01_Overall_Architecture_Part1.pdf`, `01_Overall_Architecture_Part2.pdf` | What the app does, tech stack, the main diagram, how the three repositories connect, the end-to-end request flow and the data ingestion flow. Read this first. |
| 2 | `Setup_Guide_Part1.pdf`, `Setup_Guide_Part2.pdf` | New office laptop, Windows 11, step by step, with checks and common errors. |
| 3 | `02_Backend_Platform_and_Database_Part1.pdf`, `02_Backend_Platform_and_Database_Part2.pdf` | FastAPI start-up, middleware, security, idempotency, row-level security, the five database roles, the 21 migrations. |
| 4 | `03_Backend_Config_Registry_Part1.pdf`, `03_Backend_Config_Registry_Part2.pdf`, `03_Backend_Config_Registry_Part3.pdf`, `03_Backend_Config_Registry_Part4.pdf`, `03_Backend_Config_Registry_Part5.pdf`, `03_Backend_Config_Registry_Part6.pdf`, `03_Backend_Config_Registry_Part7.pdf` | Every one of the 117 settings in `config/registry.yaml`: type, default, range, purpose, who sets it (generated from the file). |
| 5 | `03a_Backend_Config_Service_Core_and_Lead_Dashboards.pdf` | How a setting is read, changed, versioned and audited; core routes (runtime config, contacts, catalogue); lead dashboard routes. |
| 6 | `04_Backend_Auth_and_Users_Part1.pdf`, `04_Backend_Auth_and_Users_Part2.pdf` | Login, tokens, per-tab sessions, lockout, passkeys, roles and permissions. |
| 7 | `05_Backend_Tickets_and_Dispatch_Part1.pdf`, `05_Backend_Tickets_and_Dispatch_Part2.pdf`, `05_Backend_Tickets_and_Dispatch_Part3.pdf` | Ticket state machine, triage routing, approvals, offers (first come first served), visits, proof, review, rework, settle, webhook, timers. |
| 8 | `06_Backend_Agents_SERVA_FIXORA_Part1.pdf`, `06_Backend_Agents_SERVA_FIXORA_Part2.pdf` | The two chat assistants and the helper agents: safety, scope, limits, budget, step by step flows. |
| 9 | `07_Backend_LangGraph_Graphs_and_Components_Part1.pdf`, `07_Backend_LangGraph_Graphs_and_Components_Part2.pdf`, `07_Backend_LangGraph_Graphs_and_Components_Part3.pdf` | All 8 LangGraph graphs with diagrams, the LangGraph pieces in use, tracing, verifier rules. |
| 10 | `08_Backend_MCP_Gateway_Tools_Servers_Part1.pdf`, `08_Backend_MCP_Gateway_Tools_Servers_Part2.pdf` | MCP gateway, MCP tools and MCP servers in one document: the four servers, every tool, who may call what, the Tool Gateway write path, audit and undo. |
| 11 | `09_Backend_Retrieval_and_Knowledge_Part1.pdf`, `09_Backend_Retrieval_and_Knowledge_Part2.pdf` | Hybrid search, reranking, the proven-fix fast path and breaker, knowledge upload and the ingestion call. |
| 12 | `10_Backend_Learning_Loop_and_Refresh_Part1.pdf`, `10_Backend_Learning_Loop_and_Refresh_Part2.pdf` | From a closed job to a learned fix: privacy, gates, probation, outcomes, lessons and the 120-day refresh. |
| 13 | `11_Backend_Images_Notifications_Privacy_Sync.pdf` | Photo upload and reading, notifications, privacy erase and retention, offline sync, mock service system. |
| 14 | `12_Backend_Providers_and_Adapters_Part1.pdf`, `12_Backend_Providers_and_Adapters_Part2.pdf`, `12_Backend_Providers_and_Adapters_Part3.pdf` | Ports and adapters for AI, search, storage, safety, email, vision; every Azure variable name. |
| 15 | `13_Backend_Audit_Logging_and_Observability.pdf` | How agents and the whole application are audited: audit log, database trigger, agent traces, config history, JSON logs. |
| 16 | `14_Backend_Jobs_Scripts_and_Deployment_Part1.pdf`, `14_Backend_Jobs_Scripts_and_Deployment_Part2.pdf` | Job queue and worker, every script, Azure VM deployment with nginx and systemd. |
| 17 | `15_Backend_Contracts_Prompts_Seed_Eval_Tests.pdf` | OpenAPI and job contracts, prompts, seed data, evaluation sets, tests, team records. |
| 18 | `16_Frontend_App_Shell_and_API.pdf` | Routing registries, session, typed API client, SSE, offline outbox, mock mode. |
| 19 | `17_Frontend_Customer.pdf` | Customer screens: SERVA chat, tickets, equipment. |
| 20 | `18_Frontend_Engineer.pdf` | Engineer screens: jobs, board, calendar, FIXORA, finish wizard, profile. |
| 21 | `19_Frontend_Lead_and_Admin_Part1.pdf`, `19_Frontend_Lead_and_Admin_Part2.pdf` | Service lead and admin screens, Knowledge and Self learning, settings. |
| 22 | `20_Ingestion_Pipeline_Part1.pdf`, `20_Ingestion_Pipeline_Part2.pdf` | The third repository: corpus, manifest, parser, chunker, tagging, embedding, store, CLI, and its current status. |
| 23 | `Edge_Cases_Master_Part1.pdf`, `Edge_Cases_Master_Part2.pdf` | Every edge case traced trigger to result, with status and suggested fixes. |

## 4. Which file answers which question
| If you want to know | Read |
|---|---|
| What the app is and how the parts fit | 01 |
| How to run it on a laptop | Setup_Guide |
| What a setting does and its default | 03 and 03a |
| How the AI agents work and which graphs exist | 06 and 07 |
| MCP gateway, tools and servers | 08 |
| How agents and the app are audited | 13 |
| How it is deployed | 14 |
| How a document gets into the knowledge base | 09 and 20 |
| How the system learns | 10 |
| What can go wrong | Edge_Cases_Master |
| A screen or an API call | 16 to 19, then the matching backend document |

## 5. Rules these documents follow
- Based on the code as found on branch `feature/self-learning-tab` (backend and frontend) and the ingestion folder as found. Contract version 2.2.0, migrations 0001 to 0021.
- File paths are given so each statement can be checked.
- Body text is 11 pt; tables are 10 pt and code 9 to 9.5 pt so wide tables stay readable on A4.
- Diagrams are Mermaid, drawn as images.
- The markdown sources and the build script are in the `_source` folder next to these PDFs.

## 6. Things that could not be confirmed or that need a decision
- The ingestion folder as found has no loading pipeline (`pipeline.py` is one line) and no `add` command, while the backend calls both. Which ingestion version the backend was written for was not confirmed.
- Commands in the Setup Guide marked Not tested were not run on a new laptop.
- Azure services were not called while writing these documents; their behaviour is described from the code.
- Settings defaults were read from `config/registry.yaml`; a lead may have changed values in a running database.
