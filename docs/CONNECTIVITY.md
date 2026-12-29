# Connectivity: FieldServe AI with the real Azure services (secrets in Key Vault, not in `.env`)

From an empty office laptop to the application running against the deployed Azure services. All commands are for
**PowerShell**. Read section 0 first; it explains the one idea that is different from the older guides.

**State when this was written (21 Dec 2026):** the personal-account setup was tested on the development laptop with the
chat model, embeddings, Content Safety, Vision and PostgreSQL. Blob Storage and the `fsai-slm` (Phi) deployment were **not**
tested against Azure. Where a step has never run, this guide says so.

**Updated 28 Dec 2026:** the whole application was run again with the real Azure chat model, embeddings, Content Safety and
Vision on a fresh local database (first setup) and again on the same database after the engineer of every earlier repair
had been emptied (re-run of an already set up codebase). Both ended with every repair showing an engineer's name. Sections
8, 15 and 18 describe what runs on first setup, on a re-run and on a VM deploy.

Contents: 0 The idea · 1 What you need · 2 Install the tools · 3 Get the code · 4 Azure side (check or create) ·
5 Fill Key Vault · 6 The settings file · 7 Test each service · 8 First start · 9 Frontend · 10 Check the whole journey ·
11 Every day after that · 12 Moving to another Azure account · 13 Cost control · 14 What breaks · 15 Later: the VM · 16 Rules

---

## 0. The idea

| Where | What it holds |
|---|---|
| `.env` file (git-ignored) | Settings that are **not secret**: adapter names, endpoints, deployment names, budget numbers, the Key Vault name |
| **Azure Key Vault** | Every **secret**: database passwords, the admin database URL, the JWT secret, the staff password, the Azure keys |
| The running program | Gets the secrets from Key Vault at start-up and keeps them **in memory only** |

You sign in once with `az login`. The launcher `scripts/run_with_vault.py` uses that sign-in, reads the secrets, and starts
the backend. **Nothing secret is written to a file, to the OneDrive folder, or to Git.** When you close the window the
secrets are gone from the laptop.

```
az login ──► scripts/run_with_vault.py ──► Key Vault (your account may read secrets)
                     │  secrets into memory only
                     ▼
              python -m app ──► Azure PostgreSQL · Azure OpenAI/Foundry · Content Safety · Vision · Blob
```

A value you already set in the PowerShell window wins over Key Vault (handy for one-off tests).

---

## 1. What you need

| Need | Detail |
|---|---|
| Azure account | Permission to create or use a resource group, and to **read and write secrets** in the Key Vault |
| Azure resources | Section 4 lists them. The school account already has them (resource group `rg-fieldserve-school-dev`) |
| Laptop | Windows, internet, and **not** blocking `*.azure.com`, `*.vault.azure.net`, `*.postgres.database.azure.com`, `*.openai.azure.com`, `*.cognitiveservices.azure.com`, `*.blob.core.windows.net` |
| Your public IP address | The Azure PostgreSQL firewall must allow it (section 4.2). It changes at home, in the office and on a phone hotspot |
| About 30 minutes | Plus 10 to 20 minutes for the first start, which turns the documents into embeddings |

---

## 2. Install the tools (office laptop)

```powershell
winget install Git.Git
winget install OpenJS.NodeJS.22
winget install astral-sh.uv
winget install Microsoft.AzureCLI
```

Close and reopen PowerShell, then check:

```powershell
git --version ; node -v ; uv --version ; az --version
```

Behind a company proxy see `OFFICE_SETUP_GUIDE.md` section 1 (`HTTPS_PROXY`, `UV_NATIVE_TLS`). If `az login` cannot open a
browser: `az login --use-device-code`.

---

## 3. Get the code

```powershell
cd C:\work
git clone https://github.com/SiddharajShirke/ticket.git fieldserve
cd fieldserve
git checkout feature/knowledge-rag-learning
```

Work **outside OneDrive** and in a path without spaces. The three code folders must sit next to each other, with the
`corpus` folder beside them:

```
fieldserve\
  1_backend_Field_Sink_AI_Backend\
  Field_Sink_AI_Frontend\
  2_ingestion_Feild_Sink_AI_Ingestion-pipeline\
  corpus\                    (the PDFs and knowledge_base_metadata.json)
```

Install the project environments once:

```powershell
cd C:\work\fieldserve\Field_Sink_AI_Frontend ; npm ci
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
$env:UV_PROJECT_ENVIRONMENT = "$HOME\fs-venvs\backend"      # keeps the Python environment out of OneDrive
uv sync
```

(Set `UV_PROJECT_ENVIRONMENT` in every new PowerShell window where you run backend commands.)

---

## 4. Azure side: check what exists (or create it)

### 4.1 Sign in and pick the subscription

```powershell
az login
az account list --output table
az account set --subscription "<subscription name or id>"
az account show --query "{name:name, user:user.name}" --output table     # check you are in the right one
```

### 4.2 The resources

These are the school-account names. For another account use your own names and put them in section 6.

| Resource | Name (school account) | Used for |
|---|---|---|
| Resource group | `rg-fieldserve-school-dev` | Holds everything below |
| Key Vault | `kv-fsai-g2-sch-sin-01` | All secrets |
| PostgreSQL Flexible Server 16 | `psql-fsai-g2-sch-cin-01` | The database, with pgvector |
| Foundry / Azure OpenAI | `foundry-fsai-g2-sch-sin-01` | Deployments `fsai-chat` (gpt-4.1-mini), `fsai-embed` (text-embedding-3-small), `fsai-slm` (Phi-4-mini-instruct) |
| Content Safety | `safety-fsai-g2-sch-sin-01` | The guard on every message |
| Computer Vision | `vision-fsai-g2-sch-cin-01` | Reading photos (the resource must be in a region that offers Image Analysis 4.0) |
| Storage account | `stfsaig2schsin01` | Photos and uploaded documents (one **private** container) |

List what is really there:

```powershell
$rg = "rg-fieldserve-school-dev"
az resource list --resource-group $rg --query "[].{name:name, type:type, location:location}" --output table
```

**PostgreSQL checks (one time):**

1. Firewall: allow this laptop's public IP, and nothing wider.
   ```powershell
   $ip = (Invoke-RestMethod https://api.ipify.org)
   az postgres flexible-server firewall-rule create --resource-group $rg --name psql-fsai-g2-sch-cin-01 `
     --rule-name office-laptop --start-ip-address $ip --end-ip-address $ip
   ```
   (Portal route: the server → **Networking** → **Add current client IP address**.) When your IP changes, repeat it.
2. The `vector` extension must be allowed: server → **Server parameters** → `azure.extensions` includes `VECTOR`.
3. Server → **Overview**: the status is **Ready** (a stopped server refuses connections; start it with
   `az postgres flexible-server start --resource-group $rg --name psql-fsai-g2-sch-cin-01`).
4. Know the **admin user name** and **admin password** (whoever created the server has them).

**Foundry checks:** in the portal, the three deployments exist and show **Succeeded**. Write down the endpoint and the API
version the portal shows for `fsai-chat`:

```powershell
az cognitiveservices account show --resource-group $rg --name foundry-fsai-g2-sch-sin-01 --query properties.endpoint --output tsv
```

**Blob (only if you use photos in Azure):** your signed-in user needs the role **Storage Blob Data Contributor** on the
storage account (the app signs in with `az login`, there is no storage key):

```powershell
$me = az ad signed-in-user show --query id --output tsv
$sa = az storage account show --resource-group $rg --name stfsaig2schsin01 --query id --output tsv
az role assignment create --assignee $me --role "Storage Blob Data Contributor" --scope $sa
```

*Never run against Azure Blob so far. If it fails, set `ADAPTERS__BLOBSTORE=local` (photos stay on the laptop) and carry on.*

### 4.3 Permission to read and write Key Vault secrets

Which model the vault uses decides the command. Check:

```powershell
az keyvault show --name kv-fsai-g2-sch-sin-01 --query "{rbac:properties.enableRbacAuthorization, url:properties.vaultUri}"
```

- `rbac: true` (role based):
  ```powershell
  $kv = az keyvault show --name kv-fsai-g2-sch-sin-01 --query id --output tsv
  az role assignment create --assignee $me --role "Key Vault Secrets Officer" --scope $kv
  ```
  (Secrets Officer reads and writes. A person who only starts the app needs **Key Vault Secrets User**.)
- `rbac: false` (access policy):
  ```powershell
  az keyvault set-policy --name kv-fsai-g2-sch-sin-01 --upn "<your sign-in e-mail>" --secret-permissions get list set
  ```
- If the vault has its own firewall, allow your IP in the vault's **Networking** page.

Role changes take a minute or two to apply.

---

## 5. Fill Key Vault

Secret names use hyphens. Check what is already there:

```powershell
$vault = "kv-fsai-g2-sch-sin-01"
az keyvault secret list --vault-name $vault --query "[].name" --output tsv
```

### 5.1 The names the application reads

| Key Vault secret name | Becomes | What it is | Needed when |
|---|---|---|---|
| `admin-database-url` | `ADMIN_DATABASE_URL` | PostgreSQL admin login, ending in the application database name | always |
| `app-db-password` | `APP_DB_PASSWORD` | Password the app logs in with | always |
| `agent-db-password` | `AGENT_DB_PASSWORD` | Password for the agent login | always |
| `worker-db-password` | `WORKER_DB_PASSWORD` | Password for the job worker login | always |
| `ingest-db-password` | `INGEST_DB_PASSWORD` | Password for the document loader login | always |
| `migrator-db-password` | `MIGRATOR_DB_PASSWORD` | Password for the table-building login | always |
| `jwt-secret` | `JWT_SECRET` | Signs the sign-in tokens | always |
| `seed-demo-password` | `SEED_DEMO_PASSWORD` | The staff password for the lead and engineer accounts | always |
| `azure-openai-api-key` | `AZURE_OPENAI_API_KEY` | Key of the Foundry / OpenAI resource | `ADAPTERS__LLM` or `ADAPTERS__EMBEDDER` is `azure` |
| `azure-content-safety-key` | `AZURE_CONTENT_SAFETY_KEY` | Content Safety key | `ADAPTERS__GUARD=azure` |
| `azure-vision-key` | `AZURE_VISION_KEY` | Vision key | `ADAPTERS__VISION=azure` |
| `ticket-webhook-secret` | `TICKET_WEBHOOK_SECRET` | Optional: protects the ticket webhook | optional |

These are the same names `scripts/server.py` uses on the VM, so the vault works for both.

### 5.2 Create the ones that do not exist yet

The five database passwords, the JWT secret and the staff password are **chosen by you**. Make them random and store
them straight into the vault, without showing them on screen or saving them in a file:

```powershell
function New-RandomText($length) { -join ((48..57) + (65..90) + (97..122) | Get-Random -Count $length | ForEach-Object { [char]$_ }) }

foreach ($name in "app-db-password","agent-db-password","worker-db-password","ingest-db-password","migrator-db-password") {
  az keyvault secret set --vault-name $vault --name $name --value (New-RandomText 32) --output none
}
az keyvault secret set --vault-name $vault --name "jwt-secret"         --value (New-RandomText 48) --output none
az keyvault secret set --vault-name $vault --name "seed-demo-password" --value (New-RandomText 16) --output none
```

If `seed-demo-password` already exists, **do not overwrite it**: people have it. Only create what the list command did not show.
(Letters and digits only: they go into database addresses, where symbols need escaping.)

The Azure keys come from the resources themselves:

```powershell
$k = az cognitiveservices account keys list --resource-group $rg --name foundry-fsai-g2-sch-sin-01 --query key1 --output tsv
az keyvault secret set --vault-name $vault --name "azure-openai-api-key" --value $k --output none

$k = az cognitiveservices account keys list --resource-group $rg --name safety-fsai-g2-sch-sin-01 --query key1 --output tsv
az keyvault secret set --vault-name $vault --name "azure-content-safety-key" --value $k --output none

$k = az cognitiveservices account keys list --resource-group $rg --name vision-fsai-g2-sch-cin-01 --query key1 --output tsv
az keyvault secret set --vault-name $vault --name "azure-vision-key" --value $k --output none
Remove-Variable k
```

The admin database URL. Replace the user, and the password if it has symbols (`@ : / ? # %` must be written as `%40 %3A %2F %3F %23 %25`):

```powershell
$url = "postgresql://<admin user>:<admin password>@psql-fsai-g2-sch-cin-01.postgres.database.azure.com:5432/fieldserve?sslmode=require"
az keyvault secret set --vault-name $vault --name "admin-database-url" --value $url --output none
Remove-Variable url
```

`fieldserve` is the application database; the first start creates it. The name must not be `postgres`.

Check the names (values stay hidden):

```powershell
az keyvault secret list --vault-name $vault --query "[].name" --output tsv
```

Close the PowerShell window afterwards: PowerShell keeps typed commands in its history file, and a typed password would be saved
there. Prefer the random commands above, which never type a password.

---

## 6. The settings file (`.env`, no secrets)

```powershell
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
Copy-Item .env.azure.example .env
notepad .env
```

Fill the `<...>` parts. The file holds the Key Vault name, adapter names, endpoints, deployment names and the budget
numbers. **No key, password or URL with a password goes in it.** What each group does:

| Setting | Meaning |
|---|---|
| `KEY_VAULT_NAME` | The vault to read secrets from |
| `ADAPTERS__LLM`, `ADAPTERS__EMBEDDER`, `ADAPTERS__GUARD`, `ADAPTERS__VISION` | `azure` means the real service; leave out for the local stand-in |
| `ADAPTERS__BLOBSTORE` | `azure_entra` (Azure, signs in with `az login`) or `local` |
| `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_CHAT_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DEPLOYMENT` | The Foundry resource. The **deployment** names, not the model names |
| `AZURE_OPENAI_EMBED_DIMENSIONS=1536` | Must stay 1536 (the database column size) |
| `AZURE_CONTENT_SAFETY_ENDPOINT`, `AZURE_VISION_ENDPOINT` | Endpoints of those two resources |
| `AZURE_STORAGE_ACCOUNT_URL`, `AZURE_STORAGE_CONTAINER` | The storage account and its private container |
| `AGENTS__MINI_MODEL` | The cheaper deployment used after the budget is spent |
| `AGENTS__COST_PER_1K_INPUT_TOKENS`, `AGENTS__COST_PER_1K_OUTPUT_TOKENS` | Prices per 1,000 tokens in USD. **Check them against the current Azure price page**; the values in the template are only a starting point |
| `BUDGET__PER_DAY`, `BUDGET__PER_TICKET` | The application's own spending limits in USD |
| `CORPUS_DIR` | The folder with `knowledge_base_metadata.json` and the PDFs |

Model names, prices and budgets are **developer settings**: the lead cannot see or change them in the application.

---

## 7. Test each service first (a few cents)

Do this before the first full start. Each command reads the secrets from Key Vault and runs one real call:

```powershell
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
$env:UV_PROJECT_ENVIRONMENT = "$HOME\fs-venvs\backend"
az login
$env:AZURE_SMOKE = "1"
uv run python scripts/run_with_vault.py -- uv run pytest -q tests/smoke
```

The first line printed by the launcher is `Key Vault <name>: N secrets loaded into memory (names...)`. It shows names only.
Expect one passed test per service you switched on (chat model, embeddings, content safety, vision). A failure names the
service:

| Result | Likely cause |
|---|---|
| `Could not sign in to Azure` | Run `az login` |
| `Key Vault secret '...': HTTP 403` | Your account may not read secrets (section 4.3) |
| `Key Vault secret '...': HTTP 404` | That secret does not exist (section 5) |
| `401` from a model or safety test | The key in the vault belongs to another resource, or the endpoint in `.env` is wrong |
| `404 DeploymentNotFound` | `.env` holds the model name, not the deployment name |
| Vision `403` or region error | The Vision resource is in a region without Image Analysis 4.0 |

---

## 8. First start

```powershell
uv run python scripts/run_with_vault.py
```

What happens (the first time is slow, later starts are quick):

1. Secrets are read from Key Vault into memory.
2. It connects to Azure PostgreSQL with the admin login, creates the `fieldserve` database if missing, and creates the five
   logins with the passwords from the vault.
3. It builds the tables (migrations) and loads the sample data **only when the customer table is empty**. It never reloads
   over a database that already has data. Whatever an older release did not store is then filled in (section 18), so a
   database set up earlier gets the newest values on this start without losing anything.
4. It embeds the fault records and the 24 documents with the **Azure** embedding deployment (this is the slow part, 10 to 20
   minutes the first time; it skips unchanged documents on later starts).
5. It prints `API: http://localhost:8000/docs`. Leave this window open.

Check from a second window:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

Expect `"database": "connected"`.

**Do not use a database that holds real customer data for development.** The first start is meant for an empty one.

**If the database was filled earlier with the stand-in embedder**, the stored vectors are meaningless for Azure search.
Delete the fault records and reload (the app re-creates them), then re-run the document load:

```sql
DELETE FROM kb.chunks WHERE doc_id LIKE 'fault-%';
DELETE FROM kb.documents WHERE doc_id LIKE 'fault-%';
```

and start again. The start-up load then embeds them with Azure. To load every document again, see the end of section 14.

---

## 9. Frontend

```powershell
cd C:\work\fieldserve\Field_Sink_AI_Frontend
Set-Content .env "VITE_API_URL=http://localhost:8000`nVITE_MOCK_MODE=false"
npm run dev
```

Open http://localhost:5173. (The frontend `.env` holds no secret either.)

---

## 10. Check the whole journey

The staff password is the vault secret `seed-demo-password`. Read it for yourself, without a file:

```powershell
az keyvault secret show --vault-name $vault --name seed-demo-password --query value --output tsv
```

| Role | Email | Password or phone |
|---|---|---|
| Customer | `sunil.naidu.westerngateway@example.invalid` | phone `91-90000-74989` |
| Lead | `rohan.deshpande.fieldserve-demo@example.invalid` | the staff password |
| Engineer | `sneha.kulkarni.fieldserve-demo@example.invalid` | the staff password |

Walk through it:

1. **Customer:** `64HR-2142 is not working, it shows error E300`. Answer the questions, confirm, add a photo.
   Ask a plain question too: `explain how a conveyor belt tracks in simple words`.
2. **Backend window:** `triage_ticket ...: offered` means an engineer was chosen. `needs_review` means the lead gets it;
   the reason is on the ticket (`status.escalated`).
3. **Engineer:** accept the offer, open the visit pack (procedure, parts, past cases), ask the Copilot, start and finish the visit.
4. **Lead:** the ticket board, approvals, the Learning page, Settings (the model and budget settings are **not** there by design).
5. **Customer:** rate or reopen the ticket.

Use a **Major or Minor** fault for the test. A **Critical** ticket raised outside the shift hours (09:00 to 18:00 India time)
goes to the lead on purpose.

---

## 11. Every day after that

```powershell
az login                                                # when the sign-in has expired
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
$env:UV_PROJECT_ENVIRONMENT = "$HOME\fs-venvs\backend"
uv run python scripts/run_with_vault.py                 # window 1
cd ..\Field_Sink_AI_Frontend ; npm run dev              # window 2
```

If the IP address changed (new place): add it to the PostgreSQL firewall again (section 4.2).
If the server was stopped to save money: start it first (section 13).

---

## 12. Moving to another Azure account

Everything that changes is in two places: the resource names in `.env`, and the secrets in the new vault.

1. `az login` with the new account; `az account set --subscription ...`.
2. Create the resources of section 4.2 (portal or your team's template). Same deployment names make `.env` simpler.
3. Create the new vault; give yourself access (4.3); fill it (section 5). Use new random passwords.
4. Edit `.env`: `KEY_VAULT_NAME`, the endpoints, the storage account and the corpus path.
5. The database starts empty: the first start (section 8) builds it.

No code changes. The embedding deployment must be the same model (1,536 numbers) everywhere, and the vault secret names stay
the same.

---

## 13. Cost control

- Set a **budget alert** on the resource group (Cost Management → Budgets) at 50, 80 and 100 percent of your cap.
- The application's own limit (`BUDGET__PER_DAY`, `BUDGET__PER_TICKET`) moves calls to the cheaper model after the limit. It is
  **not** an Azure billing cap.
- **Stop PostgreSQL when you are not using it:**
  ```powershell
  az postgres flexible-server stop  --resource-group $rg --name psql-fsai-g2-sch-cin-01
  az postgres flexible-server start --resource-group $rg --name psql-fsai-g2-sch-cin-01
  ```
  (Azure starts a stopped server again by itself after several days.)
- Each ticket now costs several model calls: customer chat, diagnosis, the estimate (the model works it out with the
  calculator tool), the Copilot and the answer checks. Watch the first days of spending.

---

## 14. What breaks, and the fix

| What you see | Cause | Fix |
|---|---|---|
| `Could not sign in to Azure` | Not signed in, or the token expired | `az login` |
| `Key Vault secret '...': HTTP 403` | No permission on the vault, or the vault firewall blocks your IP | Section 4.3 |
| `HTTP 404` for a secret | Not created, or a different name | Section 5; names must match 5.1 |
| `Cannot reach PostgreSQL with ADMIN_DATABASE_URL` | Server stopped, or your IP is not in the firewall, or wrong user or password | Section 4.2; check `sslmode=require` |
| `ADMIN_DATABASE_URL must end with the name of the application database` | The URL ends with `/postgres` | End it with `/fieldserve` |
| `extension "vector" is not allowed` | `azure.extensions` lacks `VECTOR` | Section 4.2 point 2, then start again |
| Start-up looks stuck on the embedder | First load of all documents | Wait; it prints progress. Later starts skip unchanged documents |
| Search returns nonsense | The database holds vectors made by the stand-in embedder, or the backend and the loader use different embedding deployments | Section 8, last part; use one deployment everywhere |
| Every customer message is refused | Content Safety key or endpoint wrong, or a proxy blocks it | Run the smoke test (section 7) |
| Photos do not upload | Blob role missing, or the container name is wrong | Section 4.2 Blob, or `ADAPTERS__BLOBSTORE=local` |
| Tickets all go to the lead | See the reason on the ticket (`status.escalated`): no fault found, critical outside shift hours, no free certified engineer, three offers unanswered, or safety words | Raise a Major or Minor fault in working hours |
| `429` from a model | Quota of the deployment is used up | Raise the quota or wait; `AGENTS__MINI_MODEL` takes over after the budget is spent |
| A model answer is not JSON, a triage estimate fails | A small model ignores the format | Use a larger chat deployment for `AGENTS__TRIAGE_MODEL` |
| Backend changed but the app behaves as before | The backend window still runs the old code | `Ctrl+C`, start again |

Load all documents again (for example after changing the embedding deployment). The loader logs in as the **ingest** login,
so it needs one more vault secret, `database-url-ingest`. Create it once (the password is the one already in the vault):

```powershell
$pw = az keyvault secret show --vault-name $vault --name ingest-db-password --query value --output tsv
az keyvault secret set --vault-name $vault --name "database-url-ingest" `
  --value "postgresql://ingest:$pw@psql-fsai-g2-sch-cin-01.postgres.database.azure.com:5432/fieldserve?sslmode=require" --output none
Remove-Variable pw
```

Then, with `EMBEDDER=azure` set in `.env`:

```powershell
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
uv run python scripts/run_with_vault.py -- uv run --directory ..\2_ingestion_Feild_Sink_AI_Ingestion-pipeline fieldserve-ingest run --force
```

---

## 15. Later: the Azure VM

Not part of the laptop test. The VM uses the **same secret names** with its managed identity instead of `az login`:

- `scripts/server.py fetch-secrets` writes them to a memory-only file at each start (systemd runs it).
- Files for it: `1_backend_Field_Sink_AI_Backend/deploy/` (settings example, systemd units, nginx) and `docs/HOSTING.md`.
- `scripts/server.py first-setup` calls `python -m app --setup-only`: it prepares the database, loads the documents and
  stops (it does not start the API). `scripts/server.py deploy <tag>` then migrates and runs the backfill (section 18).
- The VM identity needs the roles **Key Vault Secrets User** and **Storage Blob Data Contributor**.
- Production refuses fake adapters: every adapter must be a real one.

---

## 16. Rules

- **No secret in any file.** Not in `.env`, not in the repository, not in OneDrive, not in a chat or a ticket.
- Passwords and keys live only in Key Vault. The launcher puts them in memory.
- Never copy a `.env` from one laptop to another; copy `.env.azure.example` and fill it again.
- Do not point a development laptop at a database that holds real customer data.
- Rotate a key if it was ever shown in a chat or a screenshot: **Keys and Endpoint** → regenerate, then update the vault secret.
- Stop what you start: close the backend and frontend windows when you finish, and stop PostgreSQL if it will sit idle.

## Local database with the real Azure services (names only, no values)

Run from `1_backend_Field_Sink_AI_Backend`, after `az login`:

    uv run python -m scripts.run_local_azure

It reads the Azure OpenAI, Content Safety, Vision and Storage secrets from the Key Vault (`kv-fsai-g2-sch-sin-01`) into
the process only, selects the Azure adapters, and keeps the data in your local database. Nothing is written to a file.
The first start embeds the corpus with `fsai-embed` (about 25 minutes for 24 documents; later starts only embed changed files).

Notes from the real run:
- Content Safety answers 429 when asked more than a few times a second. The guard waits as told and asks again
  (`AZURE_CONTENT_SAFETY_RETRIES`, default 3). A safety service that stays down shows "The safety check is busy" and is
  not counted as an attack.
- The assistant allows 10 messages a minute and 200 a day per person (`bot.rate_limit`); three blocked messages in
  10 minutes pause the assistant for 15 minutes (`bot.block_pause`).
- Passkeys are off by default. Turn them on with `auth.passkey_mode` = optional or required, and set `auth.passkey_rp_id`
  and `auth.passkey_origins` to the real host. The host that serves the frontend must allow same-origin framing
  (`X-Frame-Options: SAMEORIGIN`) for `/passkey-step`.

## 17. The three optional adapters (notifier, service system, vector store)

They are off by default. Each one is switched on with one setting and its own variables (names only; never put a value
in a file that is committed). Put the secrets in Key Vault and read them the same way as the others.

| Port | Switch | Azure resource | Variables | Key Vault secret |
|---|---|---|---|---|
| notifier (email) | `ADAPTERS__NOTIFIER=azure` | Azure Communication Services with an Email Communication Service and a verified domain | `AZURE_COMMUNICATION_CONNECTION_STRING`, `AZURE_EMAIL_SENDER` | `azure-communication-connection-string` |
| service_system | `ADAPTERS__SERVICE_SYSTEM=azure` | Azure Database for PostgreSQL (the one in `DATABASE_URL`) | none | none |
| vectorstore | `ADAPTERS__VECTORSTORE=azure` | Azure AI Search (Basic tier or above) | `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_KEY`, optional `AZURE_SEARCH_INDEX` | `azure-search-key` |

- **Notifier.** The bell keeps working (the notice is stored first). With the Azure adapter each notice is also emailed to
  the user's address in `app.users.email`; a user without an address is skipped, and a failed email is logged, never raised.
- **Service system.** Tickets, assets and work orders are read from and written to the real `svc` tables, through the same
  functions the screens use. It needs no key: it is the database.
- **Vector store.** Run `uv run python -m scripts.search_index` once to create the index, then run the document ingestion
  again to fill it. The default `pgvector` needs no extra resource and stays the recommended choice; use Azure AI Search
  only when you want the search service to scale on its own.

To try one of them with the real-Azure launcher, set the switch in the same PowerShell window before starting:

    $env:ADAPTERS__NOTIFIER = "azure"
    uv run python -m scripts.run_local_azure

(Add the variables from the table the same way, reading the value from Key Vault, for example
`az keyvault secret show --vault-name kv-fsai-g2-sch-sin-01 --name azure-search-key --query value -o tsv`, and do not echo it.)

---

## 18. What the setup command does on a new codebase and on an already set up one

One command prepares everything, and it is safe to repeat. The same steps run from `python -m app`, from
`scripts/run_local_azure.py`, from `scripts/run_with_vault.py` and from `scripts/server.py first-setup`
(all go through `scripts/localdb.py`, function `prepare`).

| Step | First time (empty database) | Re-run on a database set up earlier |
|---|---|---|
| Logins and tables (migrations up to the newest) | created | only the new migrations run |
| Sample data (`fixtures/seed`) | loaded | not loaded again (`--reseed` adds rows that are new) |
| Registry settings (including `visit.setup_minutes`, `visit.travel_speed_kmph`, `visit.road_factor`) | filled with the defaults | new settings are added; a value the lead changed is kept |
| Engineer of each earlier repair (`svc.work_orders_history.engineer_id`) | comes with the data | filled in where empty (`backfill_history_engineers`), never over a value that is set |
| Documents | embedded | only changed documents are embedded |

On a VM, `scripts/server.py deploy <tag>` runs the new migrations and then `python -m scripts.seed.run --backfill`, so a
release that adds a stored value fills it for the rows that already exist. To run the backfill by hand:

```powershell
$env:DATABASE_URL = "<the migrator or admin URL>"   # from Key Vault, never typed into a file
uv run python -m scripts.seed.run --backfill        # prints: earlier repairs with an engineer: 300
```

**Migration 0021** (the 120-day learning refresh: `last_confirmed_at` and `superseded_by` on learned fixes and lessons) fills the dates itself, so first setup, a re-run and `scripts/server.py deploy` need no extra step. Back up the shared Azure database first. The daily refresh stays off until `learning.refresh_enabled` is switched on in Settings.

**Migration 0020** (first-come-first-served offers, the ask column and the engineer column of the repair history) must be
applied after a database backup on the shared Azure database.
