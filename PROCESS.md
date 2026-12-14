# How to put tasks 151, 152, 153, 154, 156 into the backend repo (M5)

Rules followed: guide for M5 and master plan **v2.0** (one branch and one pull request per task,
`feature/FSA-<id>-short-name`, commit `FSA-<id>: what changed`, one approval, CHANGELOG row, SSOT status).

Each numbered folder in this zip is **one pull request**. Copy only that folder's contents into the repo root.
Do them in this order (the guide's day order): 151, 152, 154, 156, 153. Every folder was tested on a clean copy
of the repo after the folders before it: ruff clean, contract + unit + seed tests green.

| Folder | Branch | Files it adds or replaces (all in folders you own, plus your tests) |
|---|---|---|
| 1_FSA-151_catalogue | feature/FSA-151-product-catalogue | scripts/seed/*.py, scripts/seed/seed.toml, scripts/seed/README.md, fixtures/seed/catalogue.json, grown fixtures/product_models.json and fixtures/fault_codes.json, tests/seed/* |
| 2_FSA-152_installed_base | feature/FSA-152-installed-base | fixtures/seed/installed_base.json, grown fixtures/customers.json, fixtures/assets.json, fixtures/contacts.json, scripts/seed/seed.toml |
| 3_FSA-154_work_orders_history | feature/FSA-154-work-order-history | fixtures/seed/work_orders_history.json, scripts/seed/seed.toml |
| 4_FSA-156_labelled_tickets | feature/FSA-156-labelled-tickets | fixtures/seed/tickets_labelled.json, fixtures/seed/attachments/*, eval/ticket_ground_truth.json, scripts/seed/seed.toml |
| 5_FSA-153_engineers_users | feature/FSA-153-engineers-demo-users | fixtures/seed/engineers.json, grown fixtures/engineers.json, scripts/seed/seed.toml |

The grown `fixtures/*.json` files keep the Phase 0 starter records first and unchanged, then add your data in the
C1 shape (master plan Part 6.3: M5 grows the starter set; the same files drive the endpoints, the frontend mock
mode and the tests). `users.json` and `roles.json` are not changed. Nothing goes into `app/`, `pyproject.toml`,
`uv.lock`, `docs/plan/` or `.github/`.

## 0. Once, before the first PR (PowerShell, in the repo folder)

```
git config core.autocrlf true      # your copy shows ~94 files "modified" that only differ in line endings
git status                         # should now be clean
git checkout main
git pull
uv sync --frozen                   # if it says pgserver has no wheel: uv sync --frozen -p 3.12
uv run pytest -q                   # all green before you start
```

Unzip this file with right-click > Extract All (or `Expand-Archive`) into a folder outside the repo, for
example `C:\temp\seed_prs`. Do not take the PNGs from any other copy.

## 1. The loop for each folder (example: 151)

```
git checkout main
git pull
git checkout -b feature/FSA-151-product-catalogue
Copy-Item -Recurse -Force C:\temp\seed_prs\1_FSA-151_catalogue\* .
uv run ruff check .
uv run pytest -q tests/seed tests/contract
uv run pytest -q
```

Then, in the same branch, write your two team rows (section 3): one row at the end of `team/CHANGELOG.md`, and
change only the Status cell of your task row in `team/SSOT.md` section 6 to `Done`.

```
git add scripts/seed fixtures tests/seed eval team/CHANGELOG.md team/SSOT.md
git status                         # only your files are staged
git commit -m "FSA-151: seed program and product catalogue fixtures"
git push -u origin feature/FSA-151-product-catalogue
```

Open the pull request on GitHub (base `main`), fill the template (section 2), ask the reviewer named below.
After approval: merge, post the HANDOVER line, then start the next folder from step 1 on a fresh `main`.
Folder 2 needs folder 1 merged first (it replaces `seed.toml` and uses the seed code), and so on.

Commit messages for the others:
- `FSA-152: installed base seed fixtures (sites, assets, contracts, depots, stock)`
- `FSA-154: 300 historical work orders seed fixture`
- `FSA-156: 60 labelled tickets, held-out ground truth and error-screen photos`
- `FSA-153: engineers with skills and cert expiry, roles and demo users`

## 2. Pull request text (template boxes)

**What and why**, one line each:
- 151: `FSA-151. Seed program (scripts/seed, idempotent upsert) + product catalogue in fixtures/seed/catalogue.json.`
- 152: `FSA-152. Installed base: 30 sites, 120 assets, 120 contracts with response hours, 3 depots, 504 stock rows.`
- 154: `FSA-154. 300 historical work orders from the root-cause catalogue (fault, cause, parts, hours).`
- 156: `FSA-156. 60 NEW tickets + 10 error-screen photos; labels held out in eval/ticket_ground_truth.json.`
- 153: `FSA-153. 17 engineers with skills and cert expiry (2+ uncertified), 4 roles, 61 demo users.`

Type: **Normal task**. Tick the Definition of Done and Rules boxes (no secrets: contacts are
`example.invalid` / `PLACEHOLDER-*`, tested; no shell scripts; no vector column; no new package).

Reviewers (one approval from someone who is not you; CODEOWNERS also adds M4 for `tests/`):
151 M2 Gauri or M3 Fatema (done-when: "Catalogue JSON reviewed by M2/M3"); 152 M2; 154 M1; 156 M1; 153 M3.

## 3. Team rows (write them in the PR branch; use the next free CL number after `git pull`)

CHANGELOG row for 151 (copy, change the CL number, date and PR link):

```
| CL-0xx | <date, time> IST | M5 Deepali | backend | FSA-151 | scripts/seed/, fixtures/seed/catalogue.json, tests/seed/ | Seed program (idempotent upsert, dry run) and product catalogue: 8 models, 115 fault codes (those used by the 300 work orders and 60 new tickets), 215 root causes, 168 parts, BOM | Every module needs the same data | svc catalogue tables | M2, M3: run `uv run python -m scripts.seed catalogue`; M4: copy the grown fixtures/product_models.json and fault_codes.json into the frontend for mock mode | <PR link> | Merged |
```

The other four use the same shape. Files and "what changed" per task:
- 152: `fixtures/seed/installed_base.json, scripts/seed/seed.toml` | 28 customers, 30 sites, 120 assets, 120 contracts, 3 depots, 504 stock rows | Affects: M2 (121) can seed `installed_base`; M4 copies the grown customers, assets, contacts fixtures.
- 154: `fixtures/seed/work_orders_history.json, scripts/seed/seed.toml` | 300 closed work orders with fault, cause, parts, hours | Affects: M1 (164, 546) can use the history.
- 156: `fixtures/seed/tickets_labelled.json, fixtures/seed/attachments/, eval/ticket_ground_truth.json, scripts/seed/seed.toml` | 60 NEW tickets, 10 photos, held-out labels | Affects: M1 (182), M4 (221 eval harness reads eval/).
- 153: `fixtures/seed/engineers.json, scripts/seed/seed.toml` | 17 engineers, 4 roles, 61 demo users; staff password from SEED_DEMO_PASSWORD | Affects: M3 (176); M4 copies the grown engineers fixture; M2 sets `password_hasher` in seed.toml.

## 4. HANDOVER lines (post in the channel after each merge)

- `HANDOVER FSA-151 merged. Use: fixtures/product_models.json + fault_codes.json are grown (mock mode, endpoints); DB: uv run python -m scripts.seed catalogue. Contract change: none.`
- `HANDOVER FSA-152 merged. Use: uv run python -m scripts.seed installed_base. Contract change: none.`
- `HANDOVER FSA-154 merged. Use: fixtures/seed/work_orders_history.json or scripts.seed work_orders_history. Contract change: none.`
- `HANDOVER FSA-156 merged. Use: fixtures/seed/tickets_labelled.json; labels only in eval/ticket_ground_truth.json. Contract change: none.`
- `HANDOVER FSA-153 merged. Use: uv run python -m scripts.seed engineers_users (set SEED_DEMO_PASSWORD). Contract change: none.`

## 5. What changed compared with backend_seed.zip (and why)

1. **Full seed data in `fixtures/seed/`, shared API fixtures grown from it.** The repo's `fixtures/*.json` are
   C1-shaped and contract-tested, so the old files could not replace them. `scripts/seed/api_fixtures.py` now
   appends your data to them in the C1 shape (models, fault codes with root causes, customers with sites,
   assets, contacts, engineers), keeping the starter records; a test keeps both in sync.
2. **Held-out labels moved to `eval/`** (your folder; the eval harness reads from there).
3. **Fits migration 0001.** Tested against the real migration: the seed now fills 0001's NOT NULL columns
   (`engineer_availability` id/start/end, `users.name`, `tickets.summary`, `work_orders_history`
   `history_id`/`fix`/`hours`) and fills `app.roles` from `fixtures/roles.json` (users need it). Extra columns
   and the 9 detail tables 0001 does not have are skipped with a warning.
4. **Contacts are placeholders** (`name.company@example.invalid`, `PLACEHOLDER-...`), as the repo rules and the contract test require.
5. **DB tests use the repo's throwaway Postgres** (pgserver) and the real migration; no env var needed.
6. **Fixture version is 1.0.0**, same as `contracts/VERSION`. Growing the C7 records is planned M5 work
   (counts in the contract test are minimums) and no shape changes, so no contract PR. If M1 wants a
   CONTRACT_LOG row, that is a separate small PR.

## 6. Points to tell the team (not blockers for your PRs)

- **M1:** the extra columns and 9 detail tables in `tests/seed/reference_schema.sql` need a migration (C6:
  table owner M5 + M1) if the team wants them in the database. Until then the seed skips them.
- **M1:** CI runs on Linux. `tests/conftest.py` builds the scratch database URL with `rpartition("/")`, which
  breaks on pgserver's Linux socket URL; 14 of the repo's own database tests failed for that reason when run on
  Linux here (on Windows pgserver likely uses a TCP address, so they may pass there). If CI is red on those tests, it is not from your PR. The seed tests build
  the URL safely and pass on both.
- **M2:** set `password_hasher` in `scripts/seed/seed.toml` to the auth module's hash function.
- Fault codes: only the 115 the seed uses (106 from the 300 historical work orders, 9 more from the 60 new
  tickets), not the manuals' full 1,097; the parts list stays whole for 152's stock. Other counts follow the agreed
  dataset (8 models, 17 engineers);
  written in `seed.toml` and the README.
