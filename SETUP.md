# Backend setup

Needs Python 3.12 and uv. No database install: a local PostgreSQL comes with the packages.

```powershell
uv sync
uv run python -m app
```

Creates the database and tables, loads the sample data on the first run and starts http://localhost:8000.

Optional `.env` (copy `.env.example`; never commit it):
- `SEED_DEMO_PASSWORD`: the staff password you want.
- `ADMIN_DATABASE_URL` and the password names: use your own PostgreSQL with pgvector.
- `CORPUS_DIR`: folder of PDFs to load through the ingestion repository next to this one.

Test: `uv run pytest -q`. Re-running is safe and also updates an older database. Full guide: [docs/SETUP.md](docs/SETUP.md); Azure: [docs/CONNECTIVITY.md](docs/CONNECTIVITY.md); long walk-through: [OFFICE_SETUP_GUIDE.md](OFFICE_SETUP_GUIDE.md).
