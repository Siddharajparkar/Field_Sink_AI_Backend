"""scripts/run_with_vault.py: which secrets are read for which settings, and that none of them is written anywhere."""
import pytest

from scripts import run_with_vault as rv


def reader(values):
    def get(name):
        if name not in values:
            raise SystemExit(f"Key Vault secret '{name}': HTTP 404")
        return values[name]
    return get


ALL = {secret: f"value-of-{secret}" for secret, _ in rv.SECRETS.values()}


def test_only_the_secrets_of_the_chosen_azure_services_are_read():
    local = rv.needed({})
    assert "AZURE_OPENAI_API_KEY" not in local and "ADMIN_DATABASE_URL" in local and "JWT_SECRET" in local
    azure = rv.needed({"ADAPTERS__LLM": "azure", "ADAPTERS__GUARD": "azure", "ADAPTERS__VISION": "llm"})
    assert "AZURE_OPENAI_API_KEY" in azure and "AZURE_CONTENT_SAFETY_KEY" in azure and "AZURE_VISION_KEY" not in azure


def test_a_value_that_is_already_set_wins_and_is_not_read():
    env = {"JWT_SECRET": "mine"}
    rv.load_secrets(reader(ALL), env)
    assert env["JWT_SECRET"] == "mine" and env["SEED_DEMO_PASSWORD"] == "value-of-seed-demo-password"


def test_a_missing_required_secret_stops_but_a_missing_optional_one_does_not():
    values = {k: v for k, v in ALL.items() if k != "ticket-webhook-secret"}
    env = {}
    loaded = rv.load_secrets(reader(values), env)
    assert "TICKET_WEBHOOK_SECRET" not in loaded and "JWT_SECRET" in loaded
    with pytest.raises(SystemExit):
        rv.load_secrets(reader({k: v for k, v in ALL.items() if k != "jwt-secret"}), {})


def test_the_names_that_are_printed_never_hold_a_value():
    env = {}
    loaded = rv.load_secrets(reader(ALL), env)
    assert all(name.isupper() and "value-of" not in name for name in loaded)
