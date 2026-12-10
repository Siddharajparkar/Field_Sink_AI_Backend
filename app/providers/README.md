# providers (foundation)

The ports: LLM, Embedder, VectorStore, Guard, BlobStore, Notifier, ServiceSystem (contract C8). Seven ports: the OTP-delivery port was removed (decision D-043).
Each port folder has `interface.py` (the contract), `fake.py` (for dev and tests) and `azure.py`.
Only M1 edits the interfaces. Everyone else adds adapters.

## Pick an adapter
Set `ADAPTERS__<PORT>=<name>` (for example `ADAPTERS__BLOBSTORE=azure`). The default is `fake`.
The production profile refuses to start if any port uses a Fake.

## Add an adapter (one file, one config value)
1. Create `app/providers/<port>/<name>.py` with `IS_FAKE = False` and a `create()` function that returns the adapter.
2. Set `ADAPTERS__<PORT>=<name>`.

## Built so far
| Port | Fake | Real adapter |
|---|---|---|
| llm, embedder | yes | yes (Azure OpenAI, needs `AZURE_OPENAI_*`) |
| blobstore | yes | yes (needs `AZURE_STORAGE_*`) |
| vectorstore | yes | `pgvector` adapter (PostgreSQL `kb.chunks`, needs `DATABASE_URL`) |
| notifier | yes | `inapp` adapter (a row in `app.notifications`, needs `DATABASE_URL`) |
| guard, service_system | yes | not built yet |

The Azure adapters were tested with stub clients only (no Azure resources existed at build time).

## Test
`uv run pytest -q tests/unit/test_ports.py tests/unit/test_azure_adapters.py tests/unit/test_startup_guard.py`
