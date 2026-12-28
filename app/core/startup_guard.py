"""Startup guard: the production profile refuses to start with any Fake or mock adapter."""
from app.core.settings import Settings
from app.providers import registry

# Ports nothing reads in production. service_system is used only by the MCP stub servers, and app/modules/mcp/router.py
# mounts those outside production only; the live agents read the database through the service code. Keep this in step
# with that router: if a production path ever calls the port, remove it from here.
NOT_USED_IN_PRODUCTION = frozenset({"service_system"})


class StartupError(RuntimeError):
    pass


def check_startup(settings: Settings) -> None:
    if settings.app_profile != "production":
        return
    problems = []
    for port, name in registry.selected(settings).items():
        if port in NOT_USED_IN_PRODUCTION:
            continue
        try:
            fake = registry.is_fake(port, name)
        except registry.UnknownAdapterError as exc:
            problems.append(str(exc))
            continue
        if fake or name in {"fake", "mock"}:
            problems.append(f"{port}: adapter '{name}' is a Fake or mock")
    if not settings.jwt_secret:
        problems.append("JWT_SECRET is not set")
    if not settings.database_url:  # without one, routes would answer from the demo fixture files
        problems.append("DATABASE_URL is not set: production never serves fixture data")
    if problems:
        raise StartupError("Refusing to start in production: " + "; ".join(problems))
