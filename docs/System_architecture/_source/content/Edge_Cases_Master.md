# Edge Cases Master List

## How to read this file
Each case is traced as: **Trigger** (what happens) → **Components** (which parts react) → **Handling** (what the code does) → **User sees**. Status is **Handled**, **Partly handled** or **Not handled**. Suggested fixes for gaps are ideas only: nothing was changed in the code. Detail for each area is in the component documents.

## A. Platform, security and database
| # | Trigger | Components | Handling | User sees | Status |
|---|---|---|---|---|---|
| A1 | Same write sent twice (retry, double click) | `idempotency` middleware, `app.idempotency_keys` | stored answer replayed; 409 if the key is reused with another body or still running; stale after 120 s | same result, or a clear 409 | Handled |
| A2 | Pooled DB connection carries another person's identity | `db/rls.py` | context set per transaction (`set_config(..., true)`) | nothing leaks | Handled |
| A3 | Request with no identity | RLS policies (`app.ctx`) | no rows are shown | empty lists | Handled |
| A4 | Wrong database address | `db/session.py warm_pool` | failure at start, not at first request | start-up error | Handled |
| A5 | Database goes away | `pool_pre_ping`, `/health` | dead connections replaced; health reports `degraded` | brief errors, then recovery | Handled |
| A6 | Production started with fake adapters or demo users | `startup_guard.py`, `auth.service` | start refused with a list of problems | start-up error naming each problem | Handled |
| A7 | Two users in one browser | `X-Session-Tab`, refresh cookie per tab, `tabSession.ts` | one session per tab | each tab keeps its own user | Handled |
| A8 | Phone numbers and e-mails reach logs or model | `redaction.py`, `RedactingLLM`, `JsonFormatter` | contact details removed | hidden values | Handled |
| A9 | Guessing which accounts exist | `auth.service.authenticate` | same 401 text and equal timing | generic failure | Handled |
| A10 | Stolen spent refresh token | `pg_store.use` | use after grace revokes all tokens of the user; 10 s grace for two tabs | forced re-sign-in | Handled |
| A11 | Repeated wrong passwords | `auth.service._failures` | counters are kept **in memory** only | lock may reset on restart or differ per process | Partly handled. Fix idea: store the counters in the database |
| A12 | Lost passkey device | `admin_router.reset_passkeys` | admin reset, audited (`auth.passkeys_reset`) | user enrols again | Handled |
| A13 | Webhook replay or forgery | `tickets/webhook.verify` | HMAC plus 300 s timestamp window | 401 or rejected | Handled |
| A14 | Page reload on a deep link | `static.py`, `staticwebapp.config.json` | unknown non-API path returns `index.html` | the screen loads | Handled |
| A15 | Customer tries a lead URL | `RequireRole`, `x-roles` in contract, `guard()` | redirect (UI) and 403 (API) | login page or 403 | Handled |
| A16 | Mock MCP tools exposed in production | `mcp/router.setup` | not mounted when `APP_PROFILE=production` | not reachable | Handled |
| A17 | Single VM fails | `docs/HOSTING.md` | accepted limit | outage until restart (`Restart=always` restarts the process only) | Not handled. Fix idea: second VM or managed app service |
| A18 | Database backup before a table-changing migration | `docs/HOSTING.md` | a reminder only | possible data loss on a bad migration | Partly handled. Fix idea: `deploy` takes a backup first |

## B. Agents, safety and cost
| # | Trigger | Components | Handling | User sees | Status |
|---|---|---|---|---|---|
| B1 | AI model down or slow | `intake` rules, `copilot._within_time`, `budget` | rules still raise tickets; FIXORA returns job facts after `copilot.time_limit_seconds` | a note "assistant is slow" with facts | Handled |
| B2 | Safety service down | `refusals.is_outage`, `guard/azure.py` | message not judged, nobody blamed, user asked to retry | "busy" line | Handled |
| B3 | Message blocked by safety | `refusals.tell_lead`, `limits.stopped` | audit `safety.refused`, leads notified, pause after repeated blocks | refusal line, later a pause line | Handled |
| B4 | Too many messages | `limits.stopped`, `bot.rate_limit` | per-minute and per-day limit | "rate" reply line | Handled |
| B5 | Hidden instructions inside a manual | `retrieval._without_orders`, `copilot._sections` | passage dropped | answer without it | Handled |
| B6 | Asking about another ticket, machine or invented code | `scope._records`, `scope` graph | refused before the model | refusal line from config | Handled |
| B7 | Model invents a fault, engineer, part or number | `triage.check_estimate`, `dispatch.read_choice`, `rework.read_brief` | validated against records; retried; fallback to records or lead | "needs review" or lead assigns | Handled |
| B8 | Model arithmetic wrong | calculator MCP and `check_estimate` | Python recomputes everything | ticket goes to review, not routed with a wrong price | Handled |
| B9 | FIXORA answer without a real source | `fix_path.sufficiency`, `verify.check` | "No reliable source" | that sentence | Handled |
| B10 | Restricted text leaks to a normal role | canary tokens, `verify.leaked_canary` | dropped or answer blocked | "I cannot show this answer" | Handled |
| B11 | Spending limit reached | `budget.over_limit`, `MeteredLLM` | mini model or rules; leads told once a day | simpler answers | Handled (limits unset by default: Partly) |
| B12 | Agent write twice | Tool Gateway ledger | same key returns first result | no duplicate ticket | Handled |
| B13 | Agent role not allowed to write | `POLICIES` | `ToolAuthorizationError` | write refused | Handled |
| B14 | Work order above cost threshold | `enforce_cost_threshold` | needs approval reference | goes to lead for approval | Handled when `approval.cost_threshold` is set; otherwise **Not handled** (null means no gate) |
| B15 | No network MCP client | `mcp/client.py` empty | in-process calls only | none | Not handled by design; Fix idea: build the client when agents move out of process |
| B16 | LangGraph checkpointer not used in requests | `agents/checkpointer.py` | graphs rebuild state each call | none | Not handled (feature unused); no human-pause graphs exist |
| B17 | Agent traces have no screen | `app.agent_runs`, `agent_steps` | SQL only | developers read the tables | Partly handled. Fix idea: a lead trace viewer |

## C. Tickets, dispatch and settle
| # | Trigger | Components | Handling | User sees | Status |
|---|---|---|---|---|---|
| C1 | Two engineers accept together | `accept_offer`, `ux_offers_one_accepted` | row lock, one wins, others `withdrawn` | clear 409 "taken" | Handled |
| C2 | Slot taken between offer and accept | `accept_offer` | slot re-checked | refusal with reason | Handled |
| C3 | Two reports of one fault at once | `create_ticket` advisory lock, open-ticket limits | one ticket, rest linked or limited | existing ticket shown | Handled |
| C4 | Nobody eligible or all decline | `make_offer` end | ticket `escalated`, lead notified | lead assigns | Handled |
| C5 | Offer unanswered | `ticket_timers`, `expire_offers` | offers expire; 1 h for critical, 24 h others | next engineer offered | Handled |
| C6 | Customer never reviews | `close_unreviewed` | closed after 48 h, flagged | "no review" flag | Handled |
| C7 | Customer says "not fixed" | `rework`, `rework.max_rounds` = 2 | new work order per round with a brief; then the lead | reopened job card | Handled |
| C8 | Settle run twice | `settle.py` `ON CONFLICT DO NOTHING` | stock changes once | none | Handled |
| C9 | Wrong machine scanned | `proof.verify_asset` | `proof.flag` event and conflict | warning | Handled |
| C10 | Critical job outside shift hours | `make_offer` | still offered, lead notified | lead sees a notice | Handled |
| C11 | Invalid state change | `spec/states.yaml` | refused | 409 | Handled |
| C12 | Undo after a record changed again | `changes.undo` | refused (conflict) | 409 with a reason | Handled |
| C13 | Approval decision undo | `changes.py` | logged, not undoable | "cannot be undone here" | Handled by design |

## D. Retrieval, knowledge and ingestion
| # | Trigger | Components | Handling | User sees | Status |
|---|---|---|---|---|---|
| D1 | Role asks for a restricted manual | SQL access rule and RLS | not returned, looks missing | nothing found | Handled |
| D2 | Same file uploaded twice | `document_id` (hash), `register_upload` | same id, no second job | no change | Handled |
| D3 | Fake or binary file | `check_content` | refused | message | Handled |
| D4 | Upload larger than limit | `kb.max_upload_mb`, nginx 25 MB | refused | message or 413 | Handled |
| D5 | Fast-path fix starts failing | `breaker.check` | case put under caution; fast path off if too many fail | manuals only | Handled |
| D6 | Source document changed | `mark_stale` | learned cases marked stale | stale fixes not offered | Handled |
| D7 | Ingestion CLI has no `add` command; `run` needs `--dry-run` | `kb_admin/ingest.py`, `localdb.load_corpus`, ingestion `cli.py` | **no handling**: the job fails with the CLI error | upload shows failed with the step; 7 backend tests fail | **Not handled.** Fix idea: restore the ingestion version that has `add` and loading, or change the backend to a command that exists, and add a contract test between the repos |
| D8 | Ingestion folder or `uv` missing | `IngestError` | clear text | run shows failed | Handled |
| D9 | Wrong manifest or missing PDF | `loaders/metadata.py` | whole run stops before any write | error naming the document | Handled (loader part) |
| D10 | Fake vectors with Azure vectors in one database | `pgvector.is_local` | fake refused for a hosted database | error | Partly handled (local mixing is a rule, not a check) |
| D11 | Docs say migrations to 0020 | `docs/SETUP.md` | out of date (code has 0021) | confusing text | Not handled. Fix idea: update the line |

## E. Learning
| # | Trigger | Components | Handling | User sees | Status |
|---|---|---|---|---|---|
| E1 | Personal data in logs | `pii.redact` | removed before storing | none | Handled for known names, e-mails, phones, urls, titled names |
| E2 | Untitled name not in the database | `pii.py` | cannot be recognised | could remain in a fix text | Partly handled (limit documented in `team/DECISIONS.md`) |
| E3 | Same fix learned twice | fingerprint and cosine | linked to existing | one fix | Handled |
| E4 | Unsafe or unproven fix | gates | quarantined or stays candidate | not searchable | Handled |
| E5 | One failure | `score_outcome` | caution flag only | fix paused | Handled |
| E6 | Lesson reworded with new facts | `lesson_is_faithful` | engineer's words used | known pitfall text | Handled |
| E7 | Old fix nobody confirmed | `refresh.run` | marked replaced by newer; stays active | "Replaced by a newer fix" label | Handled when `learning.refresh_enabled` (off by default) |
| E8 | Refresh run twice | idempotent | no change | none | Handled |
| E9 | Retention vs refresh | `retention.months` 3 and `learning.window_days` 120 | different settings | none | Handled; note that closed tickets are deleted after 3 months while the 120-day window is longer, so refresh looks only at jobs not yet deleted |
| E10 | Erase a person | `privacy.erase` | preview then confirm; manual script | person's data removed | Partly handled (not scheduled and not in the UI) |

## F. Photos, notifications and offline
| # | Trigger | Components | Handling | User sees | Status |
|---|---|---|---|---|---|
| F1 | Fake image or decompression bomb | `processing.py` | type sniffed, pixel limit before decoding | refusal | Handled |
| F2 | GPS or edit marks in a photo | `processing.py`, `checks.py` | flagged then removed from the stored copy | flags for the lead | Handled |
| F3 | DB write fails after blob saved | `images/service.py` | blob deleted | upload error | Handled |
| F4 | Vision service down | `vision.fallback`, `analysis.py` | chat model reads, else saved as unreadable; never blocks | note on the photo | Handled |
| F5 | Unknown error code on a photo | `analysis.py` | kept as unknown; person asked | question to confirm | Handled |
| F6 | No network on the engineer's phone | `lib/offline/*` | cache, drafts, outbox, `/sync/batch` | "Saved copy", "to sync" badge | Handled for job notes only (only `job.notes` is replayed); other writes while offline: **Partly handled** |
| F7 | Browser storage full or crash | `storage.ts` | evict oldest cache, tmp key recovery | none | Handled |
| F8 | Notification stream drops | `useSSE`, bell polling | reconnect with backoff, fall back to polling | bell keeps updating | Handled |
| F9 | In-memory MCP and mock ledgers in production | `work_order_controls.py` | dev and test only | none | Handled by profile rules |

## G. Gaps found while documenting (to decide)
1. **D7** is the only gap that stops a feature today: document upload and corpus loading on a new database.
2. `learning.refresh_enabled` and `flags.learning_enabled` are off by default; the Self learning tab then shows an "off" state.
3. Lockout counters in memory (A11).
4. `docs/SETUP.md` still names migrations 0001 to 0020 (D11).
