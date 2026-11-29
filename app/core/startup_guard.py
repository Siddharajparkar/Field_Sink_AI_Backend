"""Startup guard: the production profile refuses to start with any Fake or mock adapter."""
from app.core.settings import Settings
from app.providers import registry


class StartupError(RuntimeError):
    pass


def check_startup(settings: Settings) -> None:
    if settings.app_profile != "production":
        return
    problems = []
    for port, name in registry.selected(settings).items():
        try:
            fake = registry.is_fake(port, name)
        except registry.UnknownAdapterError as exc:
            problems.append(str(exc))
            continue
        if fake or name in {"fake", "mock"}:
            problems.append(f"{port}: adapter '{name}' is a Fake or mock")
    if not settings.otp_hash_secret:
        problems.append("OTP_HASH_SECRET is not set")
    if not settings.jwt_secret:
        problems.append("JWT_SECRET is not set")
    if problems:
        raise StartupError("Refusing to start in production: " + "; ".join(problems))
