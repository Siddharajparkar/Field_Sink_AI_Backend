# Backend: Providers (Ports and Adapters)

## 1. What this part is, in simple words
Every outside service (the AI model, the embedder, the safety checker, file storage, email, the search index, the client's service system) sits behind a **port**: a small, fixed Python interface. A **provider** (adapter) is one real or fake implementation of a port. Code asks for "the llm" and gets whichever adapter the settings choose. This is why the app runs on a laptop with fake adapters and on Azure with real ones, with no code change.

## 2. Architecture diagram
```mermaid
flowchart LR
  APP["App code: agents, retrieval, images, notifications"] --> REG["providers/registry.get_adapter(port)"]
  ENV["env ADAPTERS__PORT=name"] --> REG
  REG --> LLM["llm: azure | fake"]
  REG --> EMB["embedder: azure | careful | fake"]
  REG --> VS["vectorstore: pgvector | azure | fake"]
  REG --> GU["guard: azure | local | fake"]
  REG --> BL["blobstore: azure | azure_entra | local | fake"]
  REG --> NO["notifier: inapp | azure | fake"]
  REG --> SS["service_system: azure | fake"]
  REG --> RR["reranker: rules | azure | fake"]
  REG --> VI["vision: llm | azure | fake"]
  SG["startup_guard"] -.-> REG
```

## 3. How selection works (`app/providers/registry.py`)
- `PORTS` = llm, embedder, vectorstore, guard, blobstore, notifier, service_system, reranker, vision.
- A file `app/providers/<port>/<name>.py` must have `IS_FAKE = True|False` and `create()`. Selected with env `ADAPTERS__<PORT>=<name>`. **A new adapter is one file plus one config value.**
- Default adapter is `fake`, except `reranker` = `rules` and `vision` = `llm`.
- `get_adapter(port)` creates one shared instance per (port, name). A real LLM is wrapped in `RedactingLLM` (`app/core/redaction.py`) so e-mail addresses and phone numbers never reach the model.
- `is_fake(port, name)` lets code (for example FIXORA) know whether a real model is in use.
- The production **startup guard** (`app/core/startup_guard.py`) refuses to start if any selected adapter has `IS_FAKE = True`. Marked fake: `blobstore/local`, `guard/local`, all `fake`.
- Unknown name: `UnknownAdapterError`.

## 4. The adapters
| Port | Adapter | Fake? | What it does | Env variable names (values are secrets: never commit) |
|---|---|---|---|---|
| llm | `azure` | no | Azure OpenAI chat: `complete(messages, model=None)` returns text and token counts | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_CHAT_DEPLOYMENT` |
| llm | `fake` | yes | deterministic stand-in for tests and demos | none |
| embedder | `azure` | no | Azure OpenAI embeddings `embed(texts)` | `AZURE_OPENAI_EMBED_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DIMENSIONS`, `AZURE_OPENAI_EMBED_SEND_DIMENSIONS` (plus the endpoint and key above) |
| embedder | `careful` | no | wrapper that retries with growing waits (`copilot.embed_retries`) | none |
| embedder | `fake` | yes | fixed-size fake vectors | none |
| vectorstore | `pgvector` | no | stores and queries vectors in PostgreSQL | uses `DATABASE_URL` |
| vectorstore | `azure` | no | Azure AI Search index | `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_INDEX`, `AZURE_SEARCH_KEY`, `AZURE_SEARCH_TIMEOUT_SECONDS` |
| vectorstore | `fake` | yes | in memory | none |
| guard | `azure` | no | Azure Content Safety: `check(text, direction)`, `check_documents(texts)` (hidden-order detection), `check_image` | `AZURE_CONTENT_SAFETY_ENDPOINT`, `AZURE_CONTENT_SAFETY_KEY`, `AZURE_CONTENT_SAFETY_TIMEOUT_SECONDS`, `AZURE_CONTENT_SAFETY_BLOCK_SEVERITY`, `AZURE_CONTENT_SAFETY_RETRIES` |
| guard | `local` | yes | rule-based checks on the laptop (`GUARD_RULES`) | none |
| guard | `fake` | yes | allows everything | none |
| blobstore | `azure` | no | Azure Blob with connection string | `AZURE_STORAGE_CONNECTION_STRING`, `AZURE_STORAGE_CONTAINER` |
| blobstore | `azure_entra` | no | Azure Blob with Entra identity (no key) | `AZURE_STORAGE_ACCOUNT_URL`, `AZURE_STORAGE_CONTAINER` |
| blobstore | `local` | yes | files in a folder; link is a `data:` URL | `LOCAL_BLOB_DIR` (default `.fieldserve/blobs` in the user folder) |
| blobstore | `fake` | yes | in memory | none |
| notifier | `inapp` | no | writes a row, no outside message | needs `DATABASE_URL` |
| notifier | `azure` | no | Azure Communication Services email | `AZURE_COMMUNICATION_CONNECTION_STRING`, `AZURE_EMAIL_SENDER`, `AZURE_EMAIL_TIMEOUT_SECONDS` |
| notifier | `fake` | yes | records only | none |
| service_system | `azure`, `fake` | no, yes | the client's service software over HTTP, or fixtures | `SERVICE_SYSTEM_URL`, `SERVICE_SYSTEM_API_KEY` (names from the mock service system README; the adapter file itself was not read for variable names) |
| reranker | `rules` | no | plain engineer rules: fault code in passage, right product, safety question prefers SOP, newest bulletin first, drops near-copies | none |
| reranker | `azure` | no | rules first, then the selected chat model scores the top 10; if slow (limit `RERANK_SECONDS`), failing or unreadable, the rules order is kept | uses the LLM variables |
| reranker | `fake` (`KeepOrder`) | yes | keeps the order | none |
| vision | `llm` | no | sends the photo to the chat model (the chat deployment must accept images) | the LLM variables |
| vision | `azure` | no | Azure AI Vision | `AZURE_VISION_ENDPOINT`, `AZURE_VISION_KEY`, `AZURE_VISION_CAPTION`, `AZURE_VISION_RETRIES`, `AZURE_VISION_TIMEOUT_SECONDS` |
| vision | `fake` | yes | fixed reading | none |

## 5. Step by step: how a request reaches a provider
1. App code calls `registry.get_adapter("llm")`.
2. `selected()` reads `ADAPTERS__LLM` (from the environment through `Settings.adapters`), else the default.
3. The module `app.providers.llm.<name>` is imported; its `create()` builds the adapter (an Azure adapter raises `RuntimeError("Missing environment variables: ...")` listing every missing name).
4. The instance is cached and returned (wrapped in `RedactingLLM` when real).

## 6. Configuration
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| `ADAPTERS__LLM`, `__EMBEDDER`, `__VECTORSTORE`, `__GUARD`, `__BLOBSTORE`, `__NOTIFIER`, `__SERVICE_SYSTEM`, `__RERANKER`, `__VISION` | pick the adapter | `fake` (reranker `rules`, vision `llm`) | unknown name stops with a clear error; fakes in production stop startup |
| Azure variables in section 4 | credentials and endpoints | none (put in `.env` or Key Vault) | missing name listed at startup |
| `APP_PROFILE` | `production` triggers the startup guard | see Setup Guide | |

## 7. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Fake adapter in production | startup refused | `startup_guard.py` |
| Safety service down | reported as "guard unavailable", not as an attack | `guard/azure.py`, `refusals.is_outage` |
| Embedder fails | retried with growing waits | `embedder/careful.py` |
| Vision fails | LLM fallback or saved as unreadable | `vision.fallback` |
| E-mail or phone in prompt | removed before the model sees it | `RedactingLLM` |
| Missing Azure variable | startup error listing the names | each adapter `create()` |
