"""scripts/server.py: settings parsing, Key Vault over REST (mock transport) and the secrets file. No Azure call."""
import sys

import httpx
import pytest

from scripts import server


class Credential:
    def get_token(self, scope):
        assert scope == "https://vault.azure.net/.default"
        return type("T", (), {"token": "TOKEN"})()


def vault(values):
    seen = []

    def handler(request: httpx.Request):
        seen.append(request)
        name = request.url.path.rsplit("/", 1)[-1]
        if name not in values:
            return httpx.Response(404, json={"error": {"code": "SecretNotFound"}})
        return httpx.Response(200, json={"value": values[name]})
    get = server.vault_reader("kv-fieldserve", httpx.Client(transport=httpx.MockTransport(handler)), Credential())
    return get, seen


def test_a_secret_is_read_with_the_token_and_api_version():
    get, seen = vault({"jwt-secret": "abc"})
    assert get("jwt-secret") == "abc"
    req = seen[0]
    assert str(req.url).startswith("https://kv-fieldserve.vault.azure.net/secrets/jwt-secret")
    assert req.url.params["api-version"] == "7.4" and req.headers["Authorization"] == "Bearer TOKEN"


def test_a_missing_secret_stops_with_its_name():
    get, _ = vault({})
    with pytest.raises(SystemExit, match="database-url"):
        get("database-url")


def test_settings_skip_comments_and_blank_values(tmp_path):
    f = tmp_path / "fieldserve.env"
    f.write_text("# note\nAPP_PROFILE=production\nKEY_VAULT_NAME=\nADAPTERS__VISION=azure\n", encoding="utf-8")
    assert server.read_settings(f) == {"APP_PROFILE": "production", "ADAPTERS__VISION": "azure"}


@pytest.mark.parametrize("vision, expected", [("azure", True), ("llm", False), (None, False)])
def test_the_vision_key_is_fetched_only_when_azure_vision_is_chosen(vision, expected):
    settings = {"ADAPTERS__VISION": vision} if vision else {}
    assert ("AZURE_VISION_KEY" in server.wanted(settings)) is expected


def test_the_secrets_file_is_private_and_quotes_special_characters(tmp_path):
    values = {name: "v" for name in server.RUNTIME.values()}
    values["database-url"] = 'postgresql+psycopg://app:p$ss"w#rd@db/fieldserve'
    get, _ = vault(values)
    out = tmp_path / "run" / "secrets.env"
    server.fetch_secrets(get, {}, out, owner=None)
    text = out.read_text(encoding="utf-8")
    assert 'DATABASE_URL="postgresql+psycopg://app:p$ss\\"w#rd@db/fieldserve"' in text
    assert len(text.splitlines()) == len(server.RUNTIME)
    if sys.platform != "win32":
        assert (out.stat().st_mode & 0o777) == 0o600


def test_a_secret_on_two_lines_is_refused():
    with pytest.raises(SystemExit):
        server.env_line("JWT_SECRET", "a\nb")


def test_a_tag_with_shell_characters_is_refused():
    with pytest.raises(SystemExit, match="tag"):
        server.main(["deploy", "v1; rm -rf /"])
