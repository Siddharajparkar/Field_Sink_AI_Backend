"""Model names, AI prices and budgets are set on the server, not by the lead."""
import pytest

from app.core.audit import MemoryAuditWriter
from app.core.config_service import MemoryConfigStore, build_config_service
from app.core.config_service.registry_file import InvalidValueError
from tests.unit import test_auth_flows
from tests.unit.test_auth_flows import API, bearer

KEYS = ["agents.mini_model", "agents.triage_model", "agents.cost_per_1k_input_tokens",
        "agents.cost_per_1k_output_tokens", "budget.per_ticket", "budget.per_day"]


client = test_auth_flows.client  # the same signed-in test app


def service():
    return build_config_service("config/registry.yaml", MemoryConfigStore(), MemoryAuditWriter())


def test_the_server_environment_sets_them(monkeypatch):
    monkeypatch.setenv("AGENTS__MINI_MODEL", "fsai-slm")
    monkeypatch.setenv("BUDGET__PER_DAY", "250.5")
    config = service()
    assert config.get("agents.mini_model") == "fsai-slm"
    assert config.get("budget.per_day") == 250.5


def test_a_wrong_value_is_named(monkeypatch):
    monkeypatch.setenv("BUDGET__PER_DAY", "lots")
    with pytest.raises(InvalidValueError, match="BUDGET__PER_DAY"):
        service()


@pytest.mark.parametrize("key", KEYS)
def test_the_lead_is_refused(client, key):
    lead = bearer(client, "lead")
    assert client.get(f"{API}/admin/config/{key}", headers=lead).status_code == 403
    assert client.put(f"{API}/admin/config/{key}", headers=lead, json={"value": 1}).status_code == 403
