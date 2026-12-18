"""Finds every module by folder convention: <package>/<name>/router.py.

router.py may expose:
  router        an APIRouter, always mounted under /api/v1
  dev_router    an APIRouter, mounted only when the profile is not production (for example dev-login)
  setup(app, settings)   optional hook for anything that is not a router (for example MCP servers).
                         It may append async context-manager factories to app.state.module_lifespans.
Adding a module never edits app/main.py.
"""
import importlib
import pkgutil
from dataclasses import dataclass

from fastapi import APIRouter, FastAPI

from app.core.settings import Settings

API_PREFIX = "/api/v1"


@dataclass
class ModuleHooks:
    name: str
    router: APIRouter
    dev_router: APIRouter | None
    setup: object | None


def discover_routers(package: str = "app.modules") -> list[ModuleHooks]:
    pkg = importlib.import_module(package)
    found = []
    for info in pkgutil.iter_modules(pkg.__path__):
        if not info.ispkg:
            continue
        try:
            mod = importlib.import_module(f"{package}.{info.name}.router")
        except ModuleNotFoundError as exc:
            # Module has no router.py yet: skip. Any other missing import is a real bug.
            if exc.name == f"{package}.{info.name}.router":
                continue
            raise
        found.append(ModuleHooks(info.name, mod.router, getattr(mod, "dev_router", None), getattr(mod, "setup", None)))
    return found


def mount_modules(app: FastAPI, packages: tuple[str, ...], settings: Settings, prefix: str = API_PREFIX) -> list[str]:
    mounted = []
    if not hasattr(app.state, "module_lifespans"):
        app.state.module_lifespans = []
    for package in packages:
        for hooks in discover_routers(package):
            app.include_router(hooks.router, prefix=prefix)
            if hooks.dev_router is not None and settings.app_profile != "production":
                app.include_router(hooks.dev_router, prefix=prefix)
            if hooks.setup is not None:
                hooks.setup(app, settings)
            mounted.append(hooks.name)
    return mounted
