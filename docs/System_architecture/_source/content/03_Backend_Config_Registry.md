# 03 Backend Configuration Registry
## 1. Purpose, in simple words
No business number is hard-coded. Every value that a person may want to change (a limit, a time, a switch, a word list) is a **key** in `config/registry.yaml` (contract C5, version 2.2.0). Each key has a type, bounds, a default and an owner. The code asks the config service, for example `get_config_service().get("offer.expiry_minutes_by_priority")`. This PDF lists all 117 keys.
## 2. How the config service works
```mermaid
flowchart LR
  Y[config/registry.yaml<br/>keys, types, bounds, defaults] --> S[ConfigService]
  E[Server environment .env<br/>developer-only keys] --> S
  P[(app.config_values and app.config_history)] <--> S
  L[Lead Settings screen<br/>PUT /admin/config/key] --> S
  S --> A[(app.audit_log)]
  S --> C[Code: get and require]
```
- **Reading** (`app/core/config_service/service.py`): `get(key)` returns, in this order, the environment value (only for developer-only keys), the stored value, then the registry default. `require(key)` raises `ConfigNotSetError` when there is no value and no default (a key marked `TODO-M1`).
- **Writing**: `set(key, value, actor, reason)` checks the value against the key's type and bounds (`registry_file.validate_value`, error `InvalidValueError`), saves a new version in `app.config_values` and a history row in `app.config_history` (`store.py`), and writes an audit entry with an undo (`inverse_op`).
- **Hot reload**: values are cached and re-read at least every 60 seconds (`MAX_RELOAD_SECONDS = 60`, key `config.reload_seconds`), so a change needs no restart. A second process sees it within one minute.
- **Developer-only keys** (`developer_only: true`: model names, prices, budgets) are set in the server environment. The name is the key in capitals with `.` replaced by `__`, for example `agents.mini_model` becomes `AGENTS__MINI_MODEL`. They win over anything stored and cannot be changed through the API.
- **Where set**: leads and admins use the Settings screen (`GET/PUT /admin/config/{key}`, `x-roles: [lead]`); the local demo start (`scripts/localdb.py`, `DEMO_CONFIG`) stores `approval.cost_threshold` 100000, `auth.lockout_minutes` 15, `estimate.labour_rate_per_hour` 2200, `flags.learning_enabled` true and the approval timers; it also forces `auth.passkey_mode` to `off` at every start.
- **If a value is wrong**: a value outside its type or bounds is refused with a validation error and nothing is stored. A key with `default: none` and `TODO-M1` makes the feature that needs it raise `ConfigNotSetError` until a person sets it.
## Group: approval
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `approval.cost_threshold` | number | none | 0 to no limit | Draft work orders at or above this need lead approval. Admin-only and audited. (No default: must be set.) Unit: currency. | lead Settings screen |
| `approval.timer_minutes_by_priority` | object | none |  | Approval due time per priority, including the CRITICAL fast lane. (No default: must be set.) | lead Settings screen |
| `approval.escalation_chain` | array | none |  | Who is notified, in order, when an approval is late. (No default: must be set.) | lead Settings screen |
## Group: sla
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `sla.response_hours_by_priority` | object | none |  | No note in the registry (No default: must be set.) | lead Settings screen |
## Group: priority
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `priority.policy` | object | none |  | Rules that turn fault severity and contract into a priority. (No default: must be set.) | lead Settings screen |
| `priority.high_hours_left` | number | 8 | 0 to 720 | Response time left at or under this makes a ticket high. | lead Settings screen |
| `priority.urgent_hours_left` | number | 2 | 0 to 720 | Response time left at or under this makes a ticket critical. | lead Settings screen |
## Group: offer
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `offer.expiry_minutes_by_priority` | object | {"critical": 60, "high": 1440, "medium": 1440, "low": 1440} |  | How long an engineer has to accept an offer before it goes to another engineer. | lead Settings screen |
| `offer.reminder_minutes_before` | integer | 30 | 0 to no limit | The engineer is reminded this long before an offer runs out. 0 sends no reminder. | lead Settings screen |
## Group: tickets
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `tickets.max_open_per_fault` | integer | 1 | 1 to no limit | Open tickets one machine may have for the same fault. A report with no fault named counts as the same fault. | lead Settings screen |
| `tickets.max_open_per_customer` | integer | 10 | 1 to no limit | Open tickets one customer may have at a time. | lead Settings screen |
## Group: history
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `history.shown` | integer | 20 | 1 to 100 | How many earlier repairs of the same fault the 'seen before' list shows. | lead Settings screen |
## Group: hold
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `hold.categories` | array | ["waiting for a part", "waiting for customer access", "sa... |  | What an engineer picks when putting a job on hold, next to the reason in their own words. | lead Settings screen |
## Group: decline
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `decline.categories` | array | ["busy", "too far", "not my skill", "on leave or unwell",... |  | What an engineer picks when declining or handing back a job, next to the reason in their own words. | lead Settings screen |
## Group: visit_pack
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `visit_pack.tools` | object | {"HI-SCAN 6040": ["Insulated tool set", "Digital multimet... |  | Tools an engineer takes, by product family. | lead Settings screen |
## Group: assignment
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `assignment.timezone_offset` | string | "+05:30" |  | Time zone of shifts and bookings, independent of the server's clock. | lead Settings screen |
| `assignment.shift_start` | string | "09:00" |  | Used for a day without a roster row. | lead Settings screen |
| `assignment.shift_end` | string | "18:00" |  | Used for a day without a roster row. | lead Settings screen |
| `assignment.days_ahead` | integer | 7 | 0 to 60 | How far ahead a free slot is looked for. | lead Settings screen |
| `assignment.default_job_hours` | number | 2 | 0.25 to 24 | Length of a job that has no estimate. | lead Settings screen |
| `assignment.first_offer` | string | "fcfs" |  | How a new job is first offered. fcfs: to every qualified engineer who is free, the first to accept gets it and it disappears for the others. ranked: the assignment model chooses one engineer. With only one qualified engineer the job is offered to that engineer either way. When nobody accepts in time, the model chooses again among the engineers who did not say no (ranked), and the lead decides when it cannot. | lead Settings screen |
| `assignment.max_offers` | integer | 3 | 1 to 20 | Engineers asked before the job goes to the lead. | lead Settings screen |
| `assignment.ai_max_retries` | integer | 2 | 0 to 5 | Extra tries when the assignment model gives no usable choice; then the lead decides. | lead Settings screen |
## Group: review
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `review.deadline_hours` | integer | 48 | 1 to no limit | Close and flag a work order if the customer does not review within 48 hours. | lead Settings screen |
## Group: estimate
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `estimate.labour_rate_per_hour` | number | none | 0 to no limit | Price of one repair hour. Without it Triage sends the ticket to the lead. (No default: must be set.) Unit: currency. | lead Settings screen |
| `estimate.max_retries` | integer | 2 | 0 to no limit | Maximum estimate retries from decision D-048. | lead Settings screen |
| `estimate.max_tool_rounds` | integer | 8 | 2 to 20 | How many calculator rounds the model may use to work out one estimate (decision D-020). | lead Settings screen |
## Group: visit
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `visit.setup_minutes` | integer | 20 | 0 to 480 | Time to set up on site (unpack, safety checks, isolating the machine), added to the repair time the engineer sees as the visit time. | lead Settings screen |
| `visit.travel_speed_kmph` | number | 40 | 5 to 120 | Average road speed used to turn the distance from the engineer's depot to the site into travel time. | lead Settings screen |
| `visit.road_factor` | number | 1.3 | 1 to 3 | Road distance as a multiple of the straight-line distance between the depot and the site. | lead Settings screen |
## Group: bot
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `bot.rate_limit` | object | {"per_minute": 10, "per_day": 200} |  | Messages one user may send the assistants. | lead Settings screen |
| `bot.block_pause` | object | {"blocked": 3, "window_minutes": 10, "pause_minutes": 15} |  | After this many blocked messages the user's assistant is paused. | lead Settings screen |
| `bot.limit_replies` | object | {"rate": "You have sent too many messages. Please try aga... |  | What the user reads when limited, or when the safety check could not be asked. | lead Settings screen |
| `bot.refusals_engineer` | object | {"other_ticket": "I can only help with the ticket you hav... |  | The engineer FIXORA's one-line refusals. | lead Settings screen |
| `bot.refusals_customer` | object | {"other_ticket": "I can only discuss your own tickets and... |  | The customer assistant's one-line refusals. | lead Settings screen |
## Group: copilot
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `copilot.history_messages` | integer | 10 | 0 to 40 | How many earlier messages of the conversation FIXORA reads when it answers. | lead Settings screen |
| `copilot.follow_ups` | array | ["Which parts do I need?", "What are the safety steps?", ... |  | Questions FIXORA offers as buttons under each answer. Empty: none are shown. | lead Settings screen |
| `copilot.history_chars` | integer | 600 | 100 to 4000 | How much of each earlier message FIXORA reads. | lead Settings screen |
| `copilot.time_limit_seconds` | integer | 20 | 2 to 120 | Longest wait for FIXORA's model step. When it is slower the engineer gets the job facts with a note, not an error (K9). | lead Settings screen |
| `copilot.embed_retries` | integer | 2 | 0 to 5 | Extra tries, with growing waits, when embedding the engineer's question fails (K9). | lead Settings screen |
## Group: auth
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `auth.passkey_mode` | string | "off" |  | Second step after the password. off: password only. optional: a user who registered a passkey must use it. required: everyone; a user with none registers one at the next sign-in. | lead Settings screen |
| `auth.passkey_rp_id` | string | "localhost" |  | The site name a passkey is tied to: the domain of the web address people use (no port, no https://). A passkey made for one value does not work for another. | lead Settings screen |
| `auth.passkey_rp_name` | string | "FieldServe AI" |  | The name the browser shows when it asks for a passkey. | lead Settings screen |
| `auth.passkey_origins` | array | ["http://localhost:5173", "http://localhost:5174", "http:... |  | The exact web addresses (with https:// and port) the sign-in page is opened from. | lead Settings screen |
| `auth.passkey_step_minutes` | integer | 5 | 1 to 30 | How long a person has to finish the passkey step after the password. | lead Settings screen |
| `auth.access_token_minutes` | integer | 15 | 1 to 1440 | Task 113 in the M2 guide says access token 15 min. | lead Settings screen |
| `auth.session_per_tab` | boolean | true |  | One sign-in per browser tab. Each tab sends its own id in the X-Session-Tab header and gets its own refresh cookie, so a customer, an engineer and a lead can be signed in side by side in one browser. Off: one shared cookie. | lead Settings screen |
| `auth.refresh_reuse_grace_seconds` | integer | 10 | 0 to 120 | A refresh token that was spent this many seconds ago still works once more: a reload can cut the answer off before the browser keeps the new token, and two tabs can refresh together. Later reuse signs the user out everywhere. | lead Settings screen |
| `auth.refresh_token_days` | integer | 7 | 1 to 365 | Task 113 in the M2 guide says refresh 7 d. | lead Settings screen |
| `auth.lockout_attempts` | integer | 5 | 1 to 100 | Task 113 says lockout after 5 fails. | lead Settings screen |
| `auth.lockout_minutes` | integer | none | 1 to 1440 | No note in the registry (No default: must be set.) | lead Settings screen |
## Group: jobs
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `jobs.stale_minutes` | integer | 30 | 1 to 1440 | A job left running this long is run again (its worker stopped). | lead Settings screen |
## Group: prompts
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `prompts.files` | object | {} |  | Use another prompt file: {name: replacement}, both under prompts/. | lead Settings screen |
## Group: agents
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `agents.copilot_tools` | array | ["search_documents", "get_section"] |  | Narrow FIXORA's read tools (search_documents, get_section). | lead Settings screen |
| `agents.mini_model` | string | "" |  | Cheaper model deployment used once a budget is spent; empty means no model call. | developer env `AGENTS__MINI_MODEL` |
| `agents.assignment_model` | string | "" |  | Model deployment that chooses the engineer; empty means the main chat model. | developer env `AGENTS__ASSIGNMENT_MODEL` |
| `agents.rework_model` | string | "" |  | Model deployment that writes the brief of a reopened ticket; empty means the main chat model. | developer env `AGENTS__REWORK_MODEL` |
| `agents.scope_model` | string | "" |  | Model deployment that judges whether an assistant may answer; empty means the main chat model. | developer env `AGENTS__SCOPE_MODEL` |
| `agents.triage_model` | string | "" |  | Model deployment for the triage graph; empty means use the main chat model. | developer env `AGENTS__TRIAGE_MODEL` |
| `agents.max_output_tokens` | object | {"scope": 40, "dispatch": 250, "intake": 400, "assist": 5... |  | Longest answer, in tokens, the model may write for each task (the graph's name). A task not listed has no cap. | developer env `AGENTS__MAX_OUTPUT_TOKENS` |
| `agents.cost_per_1k_input_tokens` | number | none | 0 to no limit | Price of 1,000 input tokens of the chat model, in the same currency as budget.per_day. Without it no AI cost is counted and the budgets do nothing. (No default: must be set.) Unit: currency. | developer env `AGENTS__COST_PER_1K_INPUT_TOKENS` |
| `agents.cost_per_1k_output_tokens` | number | none | 0 to no limit | Price of 1,000 output tokens of the chat model, in the same currency as budget.per_day. (No default: must be set.) Unit: currency. | developer env `AGENTS__COST_PER_1K_OUTPUT_TOKENS` |
## Group: kb
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `kb.max_upload_mb` | integer | 25 | 1 to 100 | Largest document the lead can upload. | lead Settings screen |
## Group: policy
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `policy.rules` | array | [{"category": "safety", "words": ["smoke", "on fire", "ca... |  | A ticket with any of these words goes to the lead instead of an engineer. | lead Settings screen |
## Group: learning
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `learning.repeat_fault_days` | integer | 30 | 1 to 365 | The same fault on the same machine within this many days counts as a repeat. | lead Settings screen |
| `learning.duplicate_similarity_threshold` | number | 0.92 | 0 to 1 | Plan task 563 says default 0.92, admin-tunable. | lead Settings screen |
| `learning.fastpath_gate_threshold` | number | 0.9 | 0 to 1 | Fast path tier 2: lowest cosine similarity of a resolved case. Cautious until real data (task 635). | lead Settings screen |
| `learning.fastpath_symptom_overlap` | number | 0.2 | 0 to 1 | Fast path tier 1: share of the case's symptom words the new ticket must use. | lead Settings screen |
| `learning.demote_after_failures` | integer | 3 | 2 to 100 | Attributed failures needed before a case can be demoted. | lead Settings screen |
| `learning.demote_failure_rate` | number | 0.5 | 0 to 1 | Share of failures needed before a case can be demoted. | lead Settings screen |
| `learning.probation_days` | integer | 14 | 0 to 365 | A case on probation with at least one followed success and no failure becomes active after this many days (K5). 0 switches the day rule off. | lead Settings screen |
| `learning.min_successes_to_activate` | integer | 2 | 1 to 50 | Followed successes that take a case from probation to active (K5). Was 1 before. | lead Settings screen |
| `learning.refresh_enabled` | boolean | false |  | Switches the daily learning refresh on (it also needs flags.learning_enabled): closed jobs of the last window_days that never reached the learning loop are queued for it, and an older fix that nobody confirmed inside the window is marked as replaced by a newer one for the same fault and model. Nothing is deleted. | lead Settings screen |
| `learning.window_days` | integer | 120 | 7 to 365 | The rolling window of the learning refresh, in days. A fix confirmed inside it (a followed success or the lead's approval) counts as recent and is ranked before older fixes. Older fixes are kept and still found. | lead Settings screen |
| `learning.recency_weight` | number | 0.25 | 0 to 1 | How much a recent confirmation lifts a learned fix in search (its score is multiplied by 1 plus this). 0 ignores age everywhere. Only a fix with at least one followed success counts as recent. | lead Settings screen |
| `learning.refresh_batch` | integer | 50 | 1 to 1000 | Most closed jobs the daily learning refresh sends to the learning loop in one run (keeps the AI cost bounded). | lead Settings screen |
| `learning.breaker_window_days` | integer | 7 | 1 to 90 | Circuit breaker (K12): days of followed fast-path fixes it looks at. | lead Settings screen |
| `learning.breaker_failure_rate` | number | 0.5 | 0.1 to 1 | Circuit breaker (K12): share of failed fast-path fixes that switches the fast path off. A single case at this rate (3 tries or more) is put under caution. | lead Settings screen |
| `learning.breaker_min_outcomes` | integer | 6 | 1 to 1000 | Circuit breaker (K12): fewest followed fast-path fixes in the window before it may switch the fast path off. | lead Settings screen |
## Group: proof
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `proof.after_photo_required` | boolean | true |  | A job cannot be finished without an after photo. | lead Settings screen |
| `proof.asset_check_required` | boolean | true |  | The machine's serial or QR code must be scanned or typed before finishing. | lead Settings screen |
| `proof.min_sharpness` | number | 20 | 0 to 100000 | A photo with less edge detail is flagged as blurry. | lead Settings screen |
| `proof.max_photo_age_hours` | number | 24 | 1 to 8760 | A photo taken longer ago is flagged. | lead Settings screen |
| `proof.max_distance_m` | number | 1000 | 10 to 1000000 | A photo taken farther from the site is flagged. | lead Settings screen |
## Group: retry
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `retry.max_attempts` | integer | none | 0 to 20 | No note in the registry (No default: must be set.) | lead Settings screen |
| `retry.backoff_base_seconds` | number | none | 0 to no limit | No note in the registry (No default: must be set.) | lead Settings screen |
| `retry.backoff_max_seconds` | number | none | 0 to no limit | No note in the registry (No default: must be set.) | lead Settings screen |
## Group: retention
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `retention.months` | integer | 3 | 1 to 120 | Months to keep data. Once a day, closed or cancelled tickets with their chats, photos, readings, AI runs and timeline, plus notifications and finished jobs older than this, are deleted. Open tickets, the audit log, the knowledge base, learned cases, users and passkeys are never deleted. | lead Settings screen |
## Group: consent
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `consent.notice_version` | string | none |  | No note in the registry (No default: must be set.) | lead Settings screen |
## Group: budget
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `budget.per_ticket` | number | none | 0 to no limit | LLM spend per ticket, then switch to the mini model. (No default: must be set.) | developer env `BUDGET__PER_TICKET` |
| `budget.per_day` | number | none | 0 to no limit | No note in the registry (No default: must be set.) | developer env `BUDGET__PER_DAY` |
| `budget.per_day_by_task` | object | {} |  | LLM spend per day for one task (the graph's name), in the same currency as budget.per_day. A task over its limit uses the mini model or its built-in rules. | developer env `BUDGET__PER_DAY_BY_TASK` |
## Group: rework
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `rework.max_rounds` | integer | 2 | 0 to 10 | How many times a customer may say the fix did not work and have the ticket assigned again. After that the ticket goes to the lead. 0 sends it to the lead at once. | lead Settings screen |
| `rework.context_chars` | integer | 1800 | 200 to 8000 | How much of the earlier rounds (visit notes, customer words, brief) FIXORA and the assignment model read. | lead Settings screen |
## Group: assist
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `assist.history_messages` | integer | 6 | 0 to 40 | How many earlier messages the customer assistant reads when it answers. | lead Settings screen |
## Group: retrieval
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `retrieval.top_k` | integer | 8 | 1 to 50 | Plan task 162: return the top 8 chunks with their ids (FIXORA then keeps the best 4). | lead Settings screen |
| `retrieval.min_score` | number | 0 | 0 to 1 | Floor on the cosine similarity of vector-only matches. 0 means no floor until the eval sets (tasks 222, 676). | lead Settings screen |
## Group: ingestion
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `ingestion.chunk_tokens` | integer | 400 | 50 to 2000 | Structure file says about 400 tokens. | lead Settings screen |
| `ingestion.chunk_overlap_percent` | integer | 15 | 0 to 50 | Structure file says 15 percent overlap. | lead Settings screen |
| `ingestion.embed_batch_size` | integer | 16 | 1 to 256 | Plan task 544 says batches of 16. | lead Settings screen |
## Group: config
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `config.reload_seconds` | integer | 60 | 1 to 600 | Plan says hot reload within 60 seconds. | lead Settings screen |
## Group: images
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `images.max_upload_mb` | integer | 10 | 1 to 100 | Largest image file accepted by POST /uploads, in MB. Task 401 spec says 10. | lead Settings screen |
| `images.max_pixels` | integer | 40000000 | 1000000 to 200000000 | Largest width x height decoded (decompression-bomb guard). 40 MP covers laptop screenshots and phone photos. | lead Settings screen |
| `images.jpeg_quality` | integer | 90 | 50 to 100 | Quality of the re-encoded JPEG. Task 401 spec says 90. | lead Settings screen |
| `images.link_ttl_seconds` | integer | 300 | 30 to 3600 | Lifetime of the read-only link from GET /uploads/{id}/link. Task 401 spec says 5 minutes. | lead Settings screen |
## Group: languages
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `languages.supported` | array | none |  | The plan keeps an English copy of each chat message. The list of languages is not stated. (No default: must be set.) | lead Settings screen |
## Group: flags
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `flags.offline_sync` | boolean | false |  | No note in the registry | lead Settings screen |
| `flags.learning_enabled` | boolean | false |  | No note in the registry | lead Settings screen |
| `flags.fastpath_enabled` | boolean | true |  | A proven earlier case is suggested first (tasks 630 to 634). | lead Settings screen |
| `flags.image_similarity` | boolean | true |  | FIXORA shows earlier cases whose photos match (643). | lead Settings screen |
## Group: vision
| Key | Type | Default | Range | Purpose (from the registry) | Set by |
|---|---|---|---|---|---|
| `vision.cost_per_call` | number | none | 0 to no limit | Price of reading one photo with Azure AI Vision, in the same currency as budget.per_day. Without it a photo reading is counted as a call but costs nothing in the budget. (No default: must be set.) Unit: currency. | developer env `VISION__COST_PER_CALL` |
| `vision.analyse_on_upload` | boolean | true |  | Read every photo once, in the background, as soon as it is stored. | lead Settings screen |
| `vision.max_per_ticket` | integer | 10 | 1 to 100 | Most photos read for one ticket (a limit on service calls). | lead Settings screen |
| `vision.fallback` | boolean | true |  | When Azure AI Vision cannot read a photo, the chat model reads it instead. | lead Settings screen |
| `vision.safety_check` | boolean | true |  | Content Safety looks at a photo before it is stored. | lead Settings screen |
| `vision.min_brightness` | number | 35 | 0 to 255 | A photo with a lower average brightness is called dark. | lead Settings screen |
| `vision.min_sharpness` | number | 15 | 0 to 5000 | A photo with less edge detail than this is called blurry. | lead Settings screen |
