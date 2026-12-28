"""Server tasks for the production VM (deploy/README.md). Python, because the repo has no shell scripts.

    python scripts/server.py fetch-secrets     root, before each start (systemd ExecStartPre): Key Vault -> memory file
    python scripts/server.py first-setup       once, as the fieldserve user: logins, tables, data, corpus
    python scripts/server.py deploy <tag> [<frontend-tag>] [<ingestion-tag>]   root: release, migrate, restart, check

Secrets come from Key Vault with the VM's managed identity (role: Key Vault Secrets User) over its REST API, so no
Azure CLI and no extra package (azure-identity and httpx are already dependencies). Key Vault names use hyphens; the
environment names are what the app reads. Settings (no secrets) are in /etc/fieldserve/fieldserve.env.
"""
import argparse
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

import httpx

SETTINGS = Path("/etc/fieldserve/fieldserve.env")
SECRETS = Path("/run/fieldserve/secrets.env")
HOME = Path("/opt/fieldserve")
SERVICE_USER = "fieldserve"
HEALTH = "http://127.0.0.1:8000/health"
API_VERSION = "7.4"

RUNTIME = {  # environment name -> Key Vault secret name; read at every start
    "DATABASE_URL": "database-url",
    "DATABASE_URL_INGEST": "database-url-ingest",
    "JWT_SECRET": "jwt-secret",
    "TICKET_WEBHOOK_SECRET": "ticket-webhook-secret",
    "AZURE_OPENAI_API_KEY": "azure-openai-api-key",
    "AZURE_CONTENT_SAFETY_KEY": "azure-content-safety-key",
}
VISION = {"AZURE_VISION_KEY": "azure-vision-key"}  # only when ADAPTERS__VISION=azure
SETUP = {  # first-setup only
    "ADMIN_DATABASE_URL": "admin-database-url",
    **{f"{role.upper()}_DB_PASSWORD": f"{role}-db-password" for role in ("app", "agent", "worker", "ingest", "migrator")},
    "JWT_SECRET": "jwt-secret",
    "SEED_DEMO_PASSWORD": "seed-demo-password",
    "AZURE_OPENAI_API_KEY": "azure-openai-api-key",
}
_TAG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$")


def read_settings(file: Path = SETTINGS) -> dict[str, str]:
    """NAME=value lines; blank values and comments are skipped."""
    out = {}
    for line in file.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.partition("=")
        name, value = name.strip(), value.strip().strip('"\'')
        if sep and value and name and not name.startswith("#"):
            out[name] = value
    return out


def vault_reader(vault: str, client: httpx.Client | None = None, credential=None):
    """`get(secret_name) -> value` for one vault, with the managed identity."""
    if credential is None:
        from azure.identity import ManagedIdentityCredential
        credential = ManagedIdentityCredential()
    client = client or httpx.Client(timeout=15)
    base = vault if vault.startswith("https://") else f"https://{vault}.vault.azure.net"
    token = credential.get_token("https://vault.azure.net/.default").token

    def get(name: str) -> str:
        resp = client.get(f"{base.rstrip('/')}/secrets/{name}", params={"api-version": API_VERSION},
                          headers={"Authorization": f"Bearer {token}"})
        if resp.status_code != 200:
            raise SystemExit(f"Key Vault secret '{name}': HTTP {resp.status_code} (does it exist, and may the VM read it?)")
        return resp.json()["value"]
    return get


def wanted(settings: dict[str, str]) -> dict[str, str]:
    return {**RUNTIME, **(VISION if settings.get("ADAPTERS__VISION") == "azure" else {})}


def env_line(name: str, value: str) -> str:
    """One systemd EnvironmentFile line. Double quotes keep $, # and spaces as they are."""
    if "\n" in value or "\r" in value:
        raise SystemExit(f"{name}: a secret may not span lines")
    return f'{name}="' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def fetch_secrets(get, settings: dict[str, str], out: Path = SECRETS, owner: str | None = SERVICE_USER) -> None:
    lines = [env_line(env, get(secret)) for env, secret in wanted(settings).items()]
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.touch(mode=0o600)
    tmp.chmod(0o600)
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if owner:
        import shutil
        shutil.chown(tmp, owner)
    tmp.replace(out)


def _vault(settings: dict[str, str]) -> str:
    vault = settings.get("KEY_VAULT_NAME")
    if not vault:
        raise SystemExit(f"Set KEY_VAULT_NAME in {SETTINGS}")
    return vault


def cmd_fetch_secrets(_args) -> int:
    settings = read_settings()
    fetch_secrets(vault_reader(_vault(settings)), settings)
    print(f"wrote {len(wanted(settings))} secrets to {SECRETS}")
    return 0


def cmd_first_setup(args) -> int:
    settings = read_settings()
    get = vault_reader(_vault(settings))
    env = {**os.environ, **settings, **{name: get(secret) for name, secret in SETUP.items()}}
    command = [sys.executable, "-m", "app", "--setup-only", *(["--reseed"] if args.reseed else [])]
    return subprocess.run(command, cwd=HOME / "backend", env=env, check=False).returncode


def as_service(command: str) -> None:
    subprocess.run(["sudo", "-u", SERVICE_USER, "-H", "bash", "-lc", command], check=True)


def checkout(repo: str, tag: str, after: str) -> None:
    path = shlex.quote(str(HOME / repo))
    as_service(f"cd {path} && git fetch --tags --quiet && git checkout --quiet {shlex.quote(tag)} && {after}")


def healthy(tries: int = 30, wait: float = 2.0) -> bool:
    for _ in range(tries):
        try:
            if '"connected"' in httpx.get(HEALTH, timeout=5).text:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(wait)
    return False


def cmd_deploy(args) -> int:
    tags = [args.tag, args.frontend_tag or args.tag, args.ingestion_tag or args.tag]
    if not all(_TAG.match(t) for t in tags):
        raise SystemExit("a tag may hold letters, digits, dot, dash, underscore and slash only")
    tag, fe_tag, in_tag = tags
    backend = HOME / "backend"
    previous = subprocess.run(["sudo", "-u", SERVICE_USER, "git", "-C", str(backend), "describe", "--tags", "--always"],
                              check=True, capture_output=True, text=True).stdout.strip()
    sync = "uv sync --frozen --no-dev"
    checkout("backend", tag, sync)
    checkout("ingestion", in_tag, sync)
    checkout("frontend", fe_tag, "npm ci --no-audit --no-fund && npm run build")
    # new migrations run with the admin login (it owns the tables); scripts/localdb.py as_system says why PGOPTIONS
    admin_url = vault_reader(_vault(read_settings()))("admin-database-url")
    subprocess.run(["sudo", "-u", SERVICE_USER, "-H", "env", f"DATABASE_URL={admin_url}", "PGOPTIONS=-c app.role=system",
                    str(backend / ".venv" / "bin" / "python"), "-m", "alembic", "upgrade", "head"],
                   cwd=backend, check=True)
    # values an older release did not store (the engineer of each earlier repair): filled once, then nothing to do
    subprocess.run(["sudo", "-u", SERVICE_USER, "-H", "env", f"DATABASE_URL={admin_url}", "PGOPTIONS=-c app.role=system",
                    str(backend / ".venv" / "bin" / "python"), "-m", "scripts.seed.run", "--backfill"],
                   cwd=backend, check=True)
    subprocess.run(["systemctl", "restart", "fieldserve-api"], check=True)
    if healthy():
        print(f"deployed {tag}")
        return 0
    print(f"health check failed; rolling the backend back to {previous}", file=sys.stderr)
    checkout("backend", previous, sync)
    subprocess.run(["systemctl", "restart", "fieldserve-api"], check=True)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch-secrets").set_defaults(run=cmd_fetch_secrets)
    setup = sub.add_parser("first-setup")
    setup.add_argument("--reseed", action="store_true", help="finish a data set a failed first run left half loaded")
    setup.set_defaults(run=cmd_first_setup)
    deploy = sub.add_parser("deploy")
    deploy.add_argument("tag")
    deploy.add_argument("frontend_tag", nargs="?")
    deploy.add_argument("ingestion_tag", nargs="?")
    deploy.set_defaults(run=cmd_deploy)
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
