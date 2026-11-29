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
        check_startup(Settings(app_profile="production", otp_hash_secret="s", jwt_secret="j"))
    assert "llm" in str(err.value) and "Fake" in str(err.value)


def test_production_refuses_create_app_with_one_fake(real_adapters):
    adapters = {**REAL, "notifier": "fake"}
    with pytest.raises(StartupError) as err:
        create_app(settings=Settings(app_profile="production", adapters=adapters, otp_hash_secret="s", jwt_secret="j"))
    assert "notifier" in str(err.value)


def test_production_refuses_missing_secrets(real_adapters):
    with pytest.raises(StartupError, match="OTP_HASH_SECRET"):
        check_startup(Settings(app_profile="production", adapters=REAL, jwt_secret="j"))
    with pytest.raises(StartupError, match="JWT_SECRET"):
        check_startup(Settings(app_profile="production", adapters=REAL, otp_hash_secret="s"))


def test_production_starts_when_nothing_is_fake(real_adapters):
    check_startup(Settings(app_profile="production", adapters=REAL, otp_hash_secret="s", jwt_secret="j"))


@pytest.mark.parametrize("profile", ["dev", "test"])
def test_dev_and_test_allow_fakes(profile):
    check_startup(Settings(app_profile=profile))
