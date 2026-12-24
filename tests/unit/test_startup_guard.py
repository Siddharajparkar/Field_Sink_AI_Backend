import pytest

from app.core.settings import Settings
from app.core.startup_guard import StartupError, check_startup
from app.main import create_app
from app.providers import registry

REAL = {port: "real_test" for port in registry.PORTS}


@pytest.fixture
def real_adapters():
    for port in registry.PORTS:
        registry.register(port, "real_test", lambda: object(), is_fake=False)
    yield
    for port in registry.PORTS:
        registry.unregister(port, "real_test")


def test_production_refuses_default_fake_adapters():
    with pytest.raises(StartupError) as err:
        check_startup(Settings(app_profile="production", jwt_secret="j", database_url="postgresql://x"))
    assert "llm" in str(err.value) and "Fake" in str(err.value)


def test_production_refuses_create_app_with_one_fake(real_adapters):
    adapters = {**REAL, "notifier": "fake"}
    with pytest.raises(StartupError) as err:
        create_app(settings=Settings(app_profile="production", adapters=adapters, jwt_secret="j", database_url="postgresql://x"))
    assert "notifier" in str(err.value)


def test_production_refuses_missing_jwt_secret(real_adapters):
    with pytest.raises(StartupError, match="JWT_SECRET"):
        check_startup(Settings(app_profile="production", adapters=REAL))


def test_production_starts_when_nothing_is_fake(real_adapters):
    check_startup(Settings(app_profile="production", adapters=REAL, jwt_secret="j", database_url="postgresql://x"))


@pytest.mark.parametrize("profile", ["dev", "test"])
def test_dev_and_test_allow_fakes(profile):
    check_startup(Settings(app_profile=profile))


def test_production_ignores_the_service_system_port(real_adapters):
    """service_system has only a fake and an unbuilt stub; production never calls it (MCP stubs are not mounted)."""
    check_startup(Settings(app_profile="production", adapters={**REAL, "service_system": "fake"}, jwt_secret="j", database_url="postgresql://x"))


def test_mcp_stub_servers_are_not_mounted_in_production(real_adapters):
    app = create_app(settings=Settings(app_profile="production", adapters=REAL, jwt_secret="j", database_url="postgresql://x"))
    assert not [r for r in app.routes if getattr(r, "path", "").startswith("/mcp")]


def test_production_refuses_to_start_without_a_database(real_adapters):
    with pytest.raises(StartupError, match="DATABASE_URL"):
        check_startup(Settings(app_profile="production", adapters=REAL, jwt_secret="j"))
