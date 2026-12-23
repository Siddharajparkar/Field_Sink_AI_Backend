"""Start the backend (or any command) with its secrets read from Azure Key Vault, so no secret is written in .env.

    uv run python scripts/run_with_vault.py                       start the backend (`python -m app`)
    uv run python scripts/run_with_vault.py --reseed              the same, with the app's own options
    uv run python scripts/run_with_vault.py -- <command> ...      run another command with the same secrets
                                                                  (the document loader, the Azure smoke tests)

You sign in once with `az login`; this script uses that sign-in (your account needs permission to read secrets in the
vault). .env keeps only settings that are not secret (adapter names, endpoints, deployment names and KEY_VAULT_NAME).
The secrets go into this process and its child only. Nothing is written to disk. A value already set in the
environment is kept and its secret is not fetched.
"""
import os
import subprocess
import sys

from scripts import localdb
from scripts.server import vault_reader

# environment name -> (Key Vault secret name, when it is needed). The names follow scripts/server.py.
ALWAYS = "always"
SECRETS = {
    "ADMIN_DATABASE_URL": ("admin-database-url", ALWAYS),
    "APP_DB_PASSWORD": ("app-db-password", ALWAYS),
    "AGENT_DB_PASSWORD": ("agent-db-password", ALWAYS),
    "WORKER_DB_PASSWORD": ("worker-db-password", ALWAYS),
    "INGEST_DB_PASSWORD": ("ingest-db-password", ALWAYS),
    "MIGRATOR_DB_PASSWORD": ("migrator-db-password", ALWAYS),
    "JWT_SECRET": ("jwt-secret", ALWAYS),
    "SEED_DEMO_PASSWORD": ("seed-demo-password", ALWAYS),
    "AZURE_OPENAI_API_KEY": ("azure-openai-api-key", ("ADAPTERS__LLM", "ADAPTERS__EMBEDDER")),
    "AZURE_CONTENT_SAFETY_KEY": ("azure-content-safety-key", ("ADAPTERS__GUARD",)),
    "AZURE_VISION_KEY": ("azure-vision-key", ("ADAPTERS__VISION",)),
    "TICKET_WEBHOOK_SECRET": ("ticket-webhook-secret", None),  # optional: used only if the secret exists
    "DATABASE_URL_INGEST": ("database-url-ingest", None),
}


def needed(env: dict[str, str]) -> dict[str, tuple[str, bool]]:
    """{environment name: (secret name, must exist)} for the settings in `env`."""
    found = {}
    for name, (secret, when) in SECRETS.items():
        if env.get(name):
            continue  # already set: it wins
        if when == ALWAYS:
            found[name] = (secret, True)
        elif when is None:
            found[name] = (secret, False)
        elif any(env.get(port) == "azure" for port in when):
            found[name] = (secret, True)
    return found


def load_secrets(get, env: dict[str, str]) -> list[str]:
    """Put the secrets into `env`. Returns the names that were set (never the values)."""
    loaded = []
    for name, (secret, must) in needed(env).items():
        try:
            env[name] = get(secret)
        except SystemExit:
            if must:
                raise
            continue
        loaded.append(name)
    return loaded


def main(argv: list[str]) -> int:
    from azure.identity import AzureCliCredential

    localdb.load_env_file()
    vault = os.environ.get("KEY_VAULT_NAME")
    if not vault:
        raise SystemExit("Set KEY_VAULT_NAME in .env (the name of the vault, for example kv-fsai-g2-sch-sin-01).")
    try:
        get = vault_reader(vault, credential=AzureCliCredential())
    except Exception as exc:  # noqa: BLE001 - the usual cause is that nobody is signed in
        raise SystemExit(f"Could not sign in to Azure ({type(exc).__name__}). Run `az login` and try again.") from None
    loaded = load_secrets(get, os.environ)
    print(f"Key Vault {vault}: {len(loaded)} secrets loaded into memory ({', '.join(loaded) or 'none needed'}).", flush=True)
    if "--" in argv:
        return subprocess.run(argv[argv.index("--") + 1:], check=False).returncode
    from app.__main__ import main as start

    return start(argv)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
