# Decisions and changes: backend

What was changed, why, and what is still not done, in plain words. Newest work is at the bottom. The one-line formal
log is `team/DECISIONS.md` (numbers `D-...`); API changes are in `team/CONTRACT_LOG.md` (`CC-...`).

**Rule:** this file is updated at the end of every build step.

## Where things stand
The end-to-end flow runs on a laptop with PostgreSQL and a stand-in (fake) AI. Nothing has run on Azure.
Work is on the branch `feature/local-e2e`, committed locally and not pushed.

## 16 December: the flow is built

### Login and roles
- **Three roles only:** customer, engineer, lead. The admin role was removed and the lead does those jobs (D-111).
- **One login form** for everyone. Customers use phone and email; staff use email and password (D-112).
- Sign-in is a signed token for 15 minutes plus a 7-day refresh cookie that works once. Five wrong tries locks the
  account for a while.

### The agents
- **Intake:** the customer chats, the chat is saved and becomes a ticket (written through the Tool Gateway).
- **Triage:** finds the likely fault, estimates cost, checks it. Under the approval limit it creates the work order and
  offers it to an engineer; above it, the lead approves first (D-110).
- **Ticket life cycle:** webhook, timers and state rules.

### Data
- The full sample data set is loaded, with a repair price per product model (migration 0007, D-113).
- One command starts everything with its own local database (D-114, D-115).

## 17 December: completing the flow

### Customer chat and safety
- Intake asks one question at a time and then asks for photos (D-116).
- Text going in and out is safety checked with word rules on the laptop, Azure Content Safety by setting (D-117).
  **Known gap:** it refuses only 2 of 10 unsafe test prompts.

### Engineer help (Copilot)
- Answers only from the engineer's own jobs and the knowledge base, with citations. Safety procedures are quoted word
  for word. Conversations are stored (migration 0008, D-118).
- It can propose "start visit" or "finish"; nothing happens until the engineer confirms (D-124).

### Closing and learning
- A closed job updates stock, parts and repair history once, then becomes a candidate lesson (D-119).
- A lesson needs a customer-confirmed cause and fix and must pass the safety check. It then goes on probation and
  becomes active after it works again (D-122). Each recommendation's result is recorded (D-123).

### Lead
- Real exception list and quality numbers. An escalated job can be sent to an engineer (D-120).

### Knowledge documents
- Text, Markdown and HTML uploads are loaded here; PDFs by the ingestion repository (D-121).
- With `CORPUS_DIR` set, starting the backend loads that folder (D-130).

### Running on your own database
- With `ADMIN_DATABASE_URL`, one command creates the database, logins, tables and data (D-125).
- Without a database the application answers "unavailable" instead of showing sample data.

### Reliability and access
- A repeated request with the same key is done once, stored in PostgreSQL (D-127).
- Triage searches the knowledge base before deciding (D-128).
- Role permissions are read from the database (D-129).

### Scope
- **Left out (MVP):** offline app, load, security and phone testing, nightly jobs, site contacts (D-131).

## 17 December: Phase 1A of the build plan

### Step 1: engineer qualifications in the database (D-132)
- **Problem:** role, level, experience and certificates were in the sample files but not stored.
- **Change:** migration 0009. A database filled earlier is completed at start; values already there are kept.
- **Result:** 17 engineers, 5 certificates, 52 certificate records (3 expired). Nothing changes on screen.

### Step 2: jobs only for qualified and free engineers (D-133, D-134)
- **Problem:** a job went to anyone certified for the model who was not off that day.
- **Now an engineer is offered a job only if** they hold a valid certificate for the model, hold every special
  certificate any cause of that fault needs, are on shift and not on leave, and have a free gap long enough.
- **Booking:** the start time is saved with the offer, so two jobs cannot overlap. If today is full, the next free slot
  within 7 days is used.
- **Choosing:** earliest day, then fewest open jobs, then nearest depot.
- **To the lead:** nobody qualified and free; three engineers did not take it; or a critical job outside 09:00-18:00.
- **Time zone** is a setting. Before, the server's clock was used, which would be wrong on a UTC Azure VM.
- **Settings** (lead can change): `assignment.timezone_offset`, `shift_start`, `shift_end`, `days_ahead`,
  `default_job_hours`, `max_offers`, `rank_order`.
- **New API:** read and set an engineer's availability by day (CC-016). Engineers see only their own.
- **Database:** migration 0010 stores the certificates each repair needs.
- **Choices to know about:**
  - A day with no roster entry counts as a normal shift, so the sample roster ending on 20 December does not stop
    allocation. Weekends are not treated differently.
  - A job longer than a shift takes one whole free shift.
  - There is no screen for availability yet, only the API.
  - On-call assignment of critical jobs is not built.

### Step 3: sample tickets in different states (D-135)
- **Problem:** all 60 sample tickets showed "Reported".
- **Now, on a new database:** 8 reported, 6 awaiting approval, 8 offered, 10 scheduled, 6 in progress, 4 awaiting
  review, 16 closed, 2 escalated. Each gets a fault its machine can have, and an engineer who passes the step 2 checks.
- **How:** through the same functions real tickets use. Numbers are in `scripts/seed/seed.toml`.
- **Turn off:** `SEED_SAMPLE_STATES=false` (use this for a real deployment).
- **Good to know:**
  - An existing database is not changed.
  - Sample offers and approvals last 3 days, so the timers do not move them straight away.
  - The closed sample jobs do not change stock or create learned cases.
  - The six approval jobs are the costliest repair, so they show the same amount.

### Fault found and fixed during step 3
On a **first** start, settings read while the data loaded were cached before the database address was known. The
server then checked sign-ins against built-in test accounts, and customers could not sign in. The cache is now cleared
before the server starts (`app/__main__.py`, with a test).

### Reminder about critical jobs
After 18:00 and before 09:00 a critical job goes to the lead instead of an engineer (step 2). For an evening demo,
change `assignment.shift_end` in the lead's settings.

### Step 4: engineer profile, "Online" removed (D-136)
- **New API** `GET /engineer/profile`: the signed-in engineer's own role, level, experience, depot, certificates
  (expired ones marked), products and open jobs. Read only, from the database. No database change.

### Step 5: Tool Gateway dashboard APIs (D-137)
- `GET /tool-gateway/context`: the three tools, their inputs, who may run them.
- `POST /tool-gateway/execute`: runs one through the same checks the agents pass: input shape (422), role (403),
  repeat key (same key, same answer; same key with other input, 409), cost limit, audit.
- **Added for people:** an engineer only their own work order; only known statuses; an approval reference must be a
  real approval of that ticket. Refusals are recorded in the audit log.
- **Good to know:** `create_ticket` makes a real ticket. Changing a work order's status here does not move the ticket.
  "On hold" approvals do not exist; an approval is pending, approved, rejected or overdue.

## Phase 1B

### Step 6: certified-only documents (D-138)
- Before: no engineer could read a restricted document at all. Now one with all its certificates (not expired) can,
  in search, Copilot answers and citations. Others cannot. Leads can. Migration **0011**.
- A lead can upload a document as "Certified engineers only".

### Step 7: safety (D-139)
- All 10 unsafe test requests are refused, the 5 harmless ones allowed. The lead is notified and it is audited.
- **Limit:** these are word rules. New wording can get through until Azure AI Content Safety is connected.

### Step 8: undo (D-140)
- The database records every change to tickets, work orders, availability, contacts and approvals. The Undo button
  on the audit screen puts a change back. Migration **0012**.
- It refuses when the record changed again since (undo the newer change first). Creating is undone by cancelling.
- **Cannot be undone:** approval decisions, sent notifications, learned cases, documents, user accounts. Undo works
  on one record at a time: it does not take back a whole workflow step that touched several.

### Step 9: the lead approves new knowledge (D-141)
- A learned fix is no longer published by itself. It waits under "Fixes waiting for your approval" on the lead's
  knowledge screen. Approve publishes it, Reject sets it aside. No database change.

### Step 10: priority and visit pack (D-142)
- Priority rises to high or critical when the response time of the contract is nearly used up, and to high when the
  estimate reaches the approval limit. The hours are settings.
- The visit pack shows the deadline, the nearest depot that has each part, and tools.
- **Replace before real use:** the tool lists (`visit_pack.tools`) are generic ones, not from your data.

## Phase 1C: privacy and tests (D-143, D-144)
- A photo is refused without consent; who agreed and when is recorded. No migration needed.
- `uv run python -m scripts.erase_person --who <email>` previews what would be erased; add `--yes` to do it (permanent).
  `--expired` clears records older than `retention.months`. Nothing runs by itself. See `docs/PRIVACY.md`.
- E-mail addresses and phone numbers are removed from logs and from text sent to a real AI model.
- New tests: every protected API refuses every other role; consent; erasure.
- **Limit:** names typed into free text are not removed from AI prompts. Backups are outside the erasure program.

## Phase 2

### Steps 1 and 2: your documents (D-145)
- A `corpus` folder next to the repositories is loaded when the app starts: 24 documents, 4 of them restricted.
  Set `CORPUS_DIR` to use another folder.
- Product names stay as in your documents, so they were **not** replaced with invented ones. The requirement text
  asked for invented models: say so if you want them renamed.
- The folder is not inside any repository. Copy it separately to a new machine.

### Step 3: mock service system and "My equipment" (D-146)
- The pretend company software now has its own web server: `python -m app.modules.mock_sms` (port 8100). It needs
  `SERVICE_SYSTEM_API_KEY`; without a key it will not start. See `app/modules/mock_sms/README.md`.
- With `SERVICE_SYSTEM_URL` set, asset, contract and stock look-ups go through that server.
- **Limit:** screens, triage and assignment still read the database directly.
- Customers have a "My equipment" page with their own machines only.

### Step 4: Copilot photos and sources (D-147)
- An attached photo is read for a fault code (only photos of that job's ticket). Before, the photo was ignored.
- With a real model, an answer is shown only after it passes the source checks; otherwise it says there is no source.
- **Limit:** the fake model cannot read pictures: it says so and asks you to type the code. Not tried with Azure.

### Steps 5 and 6: repeat faults (D-148)
- The engineer's job screen and the lead's ticket screen show "Seen before": earlier repairs, what worked,
  and what was already tried and failed.
- A fix that failed on a ticket is not recommended for it again.
- A proven earlier case is suggested first (switch: `flags.fastpath_enabled`).

### Step 7: similar past cases from a photo (D-149)
- Attach a photo in the Copilot and it names earlier cases with a matching photo.
- **Limit:** matching compares the words describing the photos, not the pictures. Real picture matching needs Azure.

### Step 8: interrupted work and photo codes (D-150)
- If the background worker stops half way, the job is picked up again after 30 minutes.
- Triage now also reads the codes and captions of the customer's photos.
- **Limit:** an interrupted AI run starts again from its beginning, not from the step where it stopped.

### Step 9: settings instead of code (D-151)
- Prompt wording, the Copilot's tools, the upload size and the stuck-job time are settings.
- The "withdraw a fix after N failures" setting was being ignored; it now works.
- **Limit:** no automatic A/B comparison of two prompts.

### Step 10: remaining gaps (D-152)
- **Fixed a hole:** a job waiting for cost approval could be moved on from the tool screen, skipping the approval.
- The lead can put an approval on hold.
- The lead's ticket timeline now also shows AI runs, the customer chat and recorded actions.
- **Not built:** re-scoping a quote, running the tool servers as separate programs.

## Phase 3
### Step 1: rules, spending limit, weekly report (D-153)
- A ticket mentioning smoke, electric shock, a gas leak or legal action goes to the lead, not straight to an engineer.
  The words are the setting `policy.rules`.
- AI spending limits (`budget.per_day`, `budget.per_ticket`) now stop model calls. They are empty until you set them,
  and prices must be set for spend to be counted.
- The lead's Overview has a "Last 7 days" card.
- **Limit:** photo reading and cited answers are not counted against the limit.

### Step 2: repeats (D-154)
- A fault that comes back on the same machine within 30 days is flagged to the lead.
- A customer's general question is answered from public documents, with the document named.
- A second report about a machine that already has an open ticket is linked to it (this existed).
- `python scripts/calibrate_duplicates.py` suggests how alike two cases must be to count as one. Useful only with
  the real AI.

### Step 3: photo proof (D-155)
- Blurry, reused, edited, old or far-away photos are flagged on the ticket for the lead. Nothing is refused.
- A job cannot be finished without an after photo and the machine's serial or QR code. Both can be switched off
  (`proof.after_photo_required`, `proof.asset_check_required`).
- **Limit:** the sharpness and distance limits are starting values; check them with real site photos.

### Step 4: queue, review screen, chat resume (D-156)
- The lead's exceptions list now includes photo problems and repeat faults. Customers do not see these notes.
- The lead can read what the system has learned (Knowledge page).
- A customer's unfinished chat is there again after signing in.
- The customer sees the before and after photos when reviewing the job.

### Steps 5 to 7: analytics, conflicts, tests (D-157)
- New lead page "Analytics".
- When an engineer replaces their notes, the earlier text is kept on the ticket.
- Tests added for reused and far-away photos, rules, budget, repeats and analytics.
- **Not done:** the evaluation set of 20 tickets and 20 questions written by real engineers (task 667). Please
  provide them; the runner comes in Phase 4.

## K1: one ingestion pipeline (18 Dec, branch feature/knowledge-rag-learning)
- An uploaded file is now loaded by the ingestion pipeline itself (`fieldserve-ingest add`), so it is cut, tagged
  and embedded exactly like a document from the corpus folder. The backend's own cutter for uploads is gone.
- The upload job fails with the pipeline's reason (for example "no text found") instead of saying "done".
- Uploads accept only manual, SOP and bulletin. New setting `INGESTION_DIR` (optional).
- Tests: the upload goes through the real pipeline and the Copilot search finds it; a bad file fails its job.
- Contract change CC-028; decision D-159.

## K2: PDF upload, honest status, Retry, certificates (18 Dec)
- `GET /kb/ingestion-runs` now says per upload: loaded (passages written and removed), unchanged, or failed with
  the step (parse, embed, write, start) and the reason. New `POST /kb/ingestion-runs/{id}/retry` for a failed one.
- Uploads may name certificates (`required_certs`) for a restricted document. Tested: a certified engineer finds the
  PDF, an uncertified one does not, the lead always does.
- The job contract allowed only public, engineer and lead; `restricted` was refused when queued. Fixed (CC-029).
- Decision D-160.

## K3: replace, remove, restore, stale cases (18 Dec)
- `DELETE /kb/documents/{id}` takes a document out of search (kept, audited); `POST /kb/documents/{id}/restore` puts it
  back. An upload with `replaces_doc_id` is a new version of a document (same id, next version number).
- After every load, remove and restore, and after the start-up corpus load, learned cases built on a changed or
  removed document are marked stale (they leave the fast path and search).
- Decision D-161, contract change CC-030.

## K4: safe embeddings and the retrieval check (18 Dec)
- `scripts/retrieval_check.py`: asks the 60 held-out ticket questions and reports the right document in the top 3 and
  top 8, the right section, and the time. Fake-embedder baseline on the real corpus: 60% / 90% / 33%, about 0.2 s.
  It refuses to start the built-in database while the app is using it.
- Decision D-162.

## K5: learning values from configuration (18 Dec)
- A learned case leaves probation after 2 followed successes (`learning.min_successes_to_activate`) or after
  `learning.probation_days` (14) with one success and no failure. Demotion uses `learning.demote_failure_rate`.
- Start-up says whether the learning loop is on. The learning numbers show on the Settings screen under Limits.
- Decision D-163.

## K6: lessons complete the learning loop (18 Dec)
- A lesson from a failed fix is checked for safety, then waits in Approvals. Approved lessons become searchable and
  are shown to engineers as "Known pitfalls" (Copilot job facts, triage evidence). Rejected or unsafe: never shown.
- Decision D-164, contract change CC-031.

## K7 and K8: a smarter customer chat (18 Dec)
- Fault codes are recognised from the catalogue; a likely fault is suggested once; the fault goes on the ticket.
- Only the machines the customer points at are listed (model or site words); one match is picked.
- Status answers say what the ticket is waiting for. Rules catch hidden instructions, requests for a person (the
  leads are told), rudeness and off-topic messages. Without a model the rules still raise the ticket.
- Decisions D-165 and D-166. No contract change.

## K9: one tier workflow in the Copilot (18 Dec)
- Fix questions get a proven fix first (tier 1 then tier 2, same gate as triage), else the manuals (tier 3).
- One embedding per question, with retries; a time limit on the model step with a job-facts answer when slow.
- The tier is stored on each answer (migration 0013) and returned in the API.
- Decision D-167, contract change CC-032.

## K10: test harness and guardrails (18 Dec)
- The retrieval check also scores citations, out-of-scope questions and time per tier; report saved in
  `eval/retrieval_report.json`. Passages with hidden instructions are left out; contact details are masked; a
  real model's checked answer also runs under a safety procedure. Decision D-168.

## K11: reranking (18 Dec)
- New adapter slot `reranker` (fake, rules, azure). The rules reranker raised the right document in the top 3 from
  60% to 85% on the real corpus, so it is on by default. Decision D-169.

## K12: circuit breaker, suggestions, Learning page (18 Dec)
- The fast path switches itself off when too many proven fixes fail; only a person switches it back on.
- Poisoned, safety-critical and contradicting lessons are handled; only a person approves.
- `GET /learning/overview` for the lead's Learning page. Decision D-170, contract change CC-033.

## Not done yet
See `../PHASE_BUILD_PLAN.md`. Phase 1 is complete. Next: Phase 2.

## History note
Commit messages were cleaned on 17 December, so commit IDs differ from GitHub's. The first push of `main` needs
`git push --force-with-lease`.
