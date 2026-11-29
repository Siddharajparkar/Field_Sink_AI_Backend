# Foundation paths

Only M1 edits these after Phase 0 (own pull request, version tag `phase0-v1.1` and so on). CODEOWNERS and the
import test read the list below: one path per line, written as `- \`path\``.
Folders end with `/`. Foundation code must never import `app/modules/*` (a test enforces it).
To ask for a change: post `FOUNDATION CHANGE: what, why` in the channel. M1 decides within 2 hours.

## Paths

- `app/main.py`
- `app/core/`
- `app/db/`
- `app/providers/`
- `app/jobs/runner.py`
- `app/jobs/registry.py`
- `scripts/db_init.py`
- `scripts/check_contract_versions.py`
- `.github/`
- `docs/FOUNDATION.md`

## Notes

- `app/db/models/` and later migration files are added by domain owners (still no imports of modules).
- `app/providers/<port>/<new adapter>.py` is how you add an adapter: adding a file is allowed, changing an existing one is not.
- `app/jobs/handlers/` is domain.
- `contracts/`, `spec/`, `config/`, `fixtures/`, `prompts/` are domain (owners in `team/SSOT.md` section 2).
- Drills that prove the extension points: `tests/drills/`.
