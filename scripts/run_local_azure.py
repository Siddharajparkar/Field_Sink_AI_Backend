"""Start the backend on a LOCAL database with the REAL Azure AI services (model, embeddings, safety, vision, blobs).

    uv run python -m scripts.run_local_azure                start the backend (`python -m app`)
    uv run python -m scripts.run_local_azure --reseed        the same, with the app's own options
    uv run python -m scripts.run_local_azure --skip-check    start without the Azure self-check (see scripts/azure_check.py)

For testing the application on your laptop without the Azure database. You sign in once with `az login`. The keys and the
addresses of the Azure services are read from Key Vault into this process only: nothing is written to disk and no value is
printed. KEY_VAULT_NAME comes from .env. A value already set in the environment (or .env) is kept.
The database is the local one (scripts/localdb.py); for the Azure database use scripts/run_with_vault.py.
"""
import os
import sys

from scripts import localdb
from scripts.server import vault_reader

FROM_VAULT = {  # environment name -> Key Vault secret name
    "AZURE_OPENAI_ENDPOINT": "azure-openai-endpoint",
    "AZURE_OPENAI_API_KEY": "azure-openai-api-key",
    "AZURE_CONTENT_SAFETY_ENDPOINT": "azure-content-safety-endpoint",
    "AZURE_CONTENT_SAFETY_KEY": "azure-content-safety-key",
    "AZURE_VISION_ENDPOINT": "azure-vision-endpoint",
    "AZURE_VISION_KEY": "azure-vision-key",
    "AZURE_STORAGE_CONNECTION_STRING": "azure-storage-connection-string",
    "SEED_DEMO_PASSWORD": "seed-demo-password",  # the demo password of every staff and customer account
}
ADAPTERS = {"ADAPTERS__LLM": "azure", "ADAPTERS__EMBEDDER": "azure", "ADAPTERS__GUARD": "azure",
            "ADAPTERS__VISION": "azure", "ADAPTERS__BLOBSTORE": "azure"}
SETTINGS = {  # not secret; the names of the deployments in the Azure AI resource
    "AZURE_OPENAI_API_VERSION": "2025-03-01-preview",
    "AZURE_OPENAI_CHAT_DEPLOYMENT": "fsai-chat",
    "AZURE_OPENAI_EMBED_DEPLOYMENT": "fsai-embed",
    "AZURE_OPENAI_EMBED_DIMENSIONS": "1536",
    "AZURE_OPENAI_EMBED_SEND_DIMENSIONS": "1",
    "AZURE_STORAGE_CONTAINER": "fieldserve",
}


def load_azure_environment() -> None:
    """Sign in with `az login`, read the secrets from Key Vault into this process, set the Azure adapters and settings.

    Nothing is written to disk and nothing is printed except the names. A value already in the environment (or .env)
    wins, so a developer can still point one service somewhere else."""
    from azure.identity import AzureCliCredential

    localdb.load_env_file()
    vault = os.environ.get("KEY_VAULT_NAME") or "kv-fsai-g2-sch-sin-01"
    try:
        get = vault_reader(vault, credential=AzureCliCredential())
    except Exception as exc:  # noqa: BLE001 - the usual cause is that nobody is signed in
        raise SystemExit(f"Could not sign in to Azure ({type(exc).__name__}). Run `az login` and try again.") from None
    loaded = []
    for name, secret in FROM_VAULT.items():
        if not os.environ.get(name):
            os.environ[name] = get(secret)
            loaded.append(name)
    for name, value in {**ADAPTERS, **SETTINGS}.items():
        os.environ.setdefault(name, value)
    print(f"Key Vault {vault}: {len(loaded)} values loaded into memory ({', '.join(loaded) or 'none needed'}). "
          "Database: local. AI: Azure.", flush=True)


def main(argv: list[str]) -> int:
    load_azure_environment()
    if "--skip-check" not in argv:
        from scripts import azure_check

        print("Checking the Azure services (one small call each):", flush=True)
        if not azure_check.report(azure_check.run()):
            raise SystemExit("An Azure service did not answer, so the backend was not started. Fix the line marked FAIL, "
                             "or start with --skip-check to run anyway.")
    argv = [a for a in argv if a != "--skip-check"]
    from app.__main__ import main as start

    return start(argv)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
