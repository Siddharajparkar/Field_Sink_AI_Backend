# Deploying FieldServe on one Linux VM

Files used by the Azure runbook (one Ubuntu 24.04 VM, no containers, decision D-021). Layout on the VM:

```
/opt/fieldserve/backend      this repository
/opt/fieldserve/ingestion    the ingestion repository (must sit next to the backend)
/opt/fieldserve/frontend     the frontend repository; its build (dist) is served by the backend
/opt/fieldserve/corpus       the PDFs and knowledge_base_metadata.json
/etc/fieldserve/fieldserve.env   settings, no secrets (from fieldserve.env.example)
/run/fieldserve/secrets.env      secrets, written from Key Vault at every service start (in memory)
```

| File | What it does |
|---|---|
| `fieldserve.env.example` | Every production setting by name. Copy to `/etc/fieldserve/fieldserve.env` and fill in |
| `../scripts/server.py fetch-secrets` | Reads the runtime secrets from Key Vault with the VM's managed identity (systemd runs it at each start) |
| `../scripts/server.py first-setup` | One time: creates the logins, tables and data on Azure PostgreSQL and loads the corpus |
| `../scripts/server.py deploy <tag>` | Updates all three repositories to a tag, builds the frontend, migrates, restarts, checks health, rolls back on failure |
| `systemd/fieldserve-api.service` | The API, the job worker and the timers in one process (`RUN_WORKER=true`) |
| `nginx/fieldserve.conf` | HTTPS in front of the app; streams unbuffered |

Run them with the backend's own Python, from `/opt/fieldserve/backend`:
`.venv/bin/python scripts/server.py <task>` (`first-setup` as the fieldserve user, `deploy` with sudo).

Order: `first-setup` once, then `systemctl enable --now fieldserve-api`, then nginx and certbot. Later releases:
`deploy <tag>`. Checks after each deploy: `docs/HOSTING.md` section 4.

Key Vault secrets (names with hyphens). Read at every start: `database-url`, `database-url-ingest`, `jwt-secret`,
`ticket-webhook-secret`, `azure-openai-api-key`, `azure-content-safety-key`, and `azure-vision-key` when
`ADAPTERS__VISION=azure`. Read by first-setup only: `admin-database-url`, `app-db-password`, `agent-db-password`,
`worker-db-password`, `ingest-db-password`, `migrator-db-password`, `seed-demo-password`. Deploy reads
`admin-database-url` to run new migrations.
