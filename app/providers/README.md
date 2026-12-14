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
| llm, embedder | yes | yes (Azure OpenAI or Foundry, needs `AZURE_OPENAI_*`; 10 s timeout, answer length cap, embedding size check) |
| blobstore | yes | yes (needs `AZURE_STORAGE_*`) |
| vectorstore | yes | `pgvector` adapter (PostgreSQL `kb.chunks`, needs `DATABASE_URL`) |
| notifier | yes | `inapp` adapter (a row in `app.notifications`, needs `DATABASE_URL`) |
| guard | yes | yes (`azure`: Azure AI Content Safety over HTTPS, Prompt Shields on input; fails closed; needs `AZURE_CONTENT_SAFETY_*`) |
| service_system | yes | not built yet (M2, task 673) |

There is no Azure vector store (vectors are in PostgreSQL, D-019) and no mailer (no email or SMS, D-023: the in-app notifier is the notifier).

The Azure adapters are tested with stub clients and a mock HTTP transport, so the normal tests never call Azure and cost nothing. `tests/smoke` has three opt-in checks against the real resources (`AZURE_SMOKE=1`, a few cents).

## Test
`uv run pytest -q tests/unit/test_ports.py tests/unit/test_azure_adapters.py tests/unit/test_startup_guard.py`
