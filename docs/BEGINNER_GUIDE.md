> Written before 17 Dec 2026. Setup is now one command: see [../OFFICE_SETUP_GUIDE.md](../OFFICE_SETUP_GUIDE.md); current state: [STATUS.md](STATUS.md).

# BEGINNER_GUIDE: start here

You are replacing the code on the office laptop with this code base. Follow the parts in order. Each part says what you should see. If you do not see it, stop and read "When it goes wrong" at the end.

## What is in the box
| Folder | What it is |
|---|---|
| `backend` repo (`Field_Sink_AI_Backend-main`) | The API, the worker, the database migrations, the rules, the docs |
| `ingestion` repo (`Feild_Sink_AI_Ingestion-pipeline-main`) | The command that reads manuals and loads them into the knowledge base |
| The frontend | Priyanshu's repo, not in this box. His guide: `docs/FRONTEND_INTEGRATION.md` |

## Part 1: put the new code on your laptop WITHOUT losing anyone's work
Do **not** delete your old folder and paste the new one. Your old folder has git history and branches the zip does not have.
1. Open PowerShell in your **existing** backend folder. Run `git status`. If it lists changes you want to keep, commit them: `git add -A` then `git commit -m "save my work"`.
2. Make a safety branch: `git switch -c feature/FSA-integration-m1m3`.
3. Unzip the new code to a **different** folder, for example `C:\work\new-backend`.
4. Copy the files from the new folder over the old folder (Explorer "Copy and replace"). Do **not** copy a `.env` file or the `.venv` folder.
5. Run `git status`, then `git diff` to see what changed. Read the list. Everything in `docs/STATUS.md` should match.
6. Commit locally: `git add -A` then `git commit -m "Integration: ticket lifecycle, hardening, docs"`. **Do not push** until you are happy.
7. Do the same for the ingestion repo (its own folder, its own branch).

## Part 2: install and test (no Azure needed)
Follow `docs/SETUP.md` sections 2, 3 and 6. In short:
```
uv sync --frozen
uv run pytest -q
uv run ruff check .
```
You should see **hundreds of tests pass** and `All checks passed!`. On Python 3.13 some database tests are skipped; use Python 3.11 or 3.12 to run them all. Ingestion: the same three commands in its folder (`uv sync`, `uv run pytest -q`).

## Part 3: look at it working locally
`docs/SETUP.md` section 6 steps 4 and 5 and section 7: start the API, open `/health`, `/docs`, log in with `dev-login`.

## Part 4: understand what is built
1. Read `docs/STATUS.md` (what is built, what is not, and why).
2. Read `docs/END_TO_END_WORKFLOW.md` (one job from chat to closed ticket).
3. Read `team/SSOT.md` for the full task table, `team/DECISIONS.md` for the decisions, `team/CHANGELOG.md` for the history.

## Part 5: connect Azure
Follow `docs/AZURE_CONNECT.md` from step 0 to step 9, in order, running the test after each service. Then, for the knowledge, the ingestion repo's `ingestion_plan/16_BEGINNER_RUNBOOK.md`.

## Part 6: tell your team
Send each person their file:
| Person | File |
|---|---|
| Priyanshu (frontend) | `docs/FRONTEND_INTEGRATION.md` |
| Gauri (M2) | `docs/HANDOFF_M2_GAURI.md` |
| Fatema (M3) | `docs/HANDOFF_M3_FATEMA.md` |
| Deepali (M5) | `docs/HANDOFF_M5_DEEPALI.md` |

## Part 7: go live on the VM
`docs/HOSTING.md`.

## When it goes wrong
| Problem | What to do |
|---|---|
| `uv` is not found | Close and reopen PowerShell. See `docs/SETUP.md` section 10. |
| Tests skip a lot | You are on Python 3.13. Install 3.12 and run `uv sync --frozen --python 3.12`. |
| Port 8000 busy | Add `--port 8001` to the uvicorn command. |
| `503 Configuration value not set` | The admin has not set the three config values (`docs/AZURE_CONNECT.md` step 7). |
| App will not start in production | A port still uses a Fake adapter, or `JWT_SECRET` is missing. This is on purpose. |
| Anything with Azure | The table at the end of `docs/AZURE_CONNECT.md`. |
Never paste a secret into a chat, a file in the repo or a commit. If you did, change that secret in Azure at once.
