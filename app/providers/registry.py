"""Adapter registry. A new adapter is ONE file plus ONE config value.

Convention: app/providers/<port>/<name>.py with
    IS_FAKE = True or False
    def create(): ...   # returns the adapter object
Select it with the env var ADAPTERS__<PORT>=<name> (for example ADAPTERS__NOTIFIER=email).
Default is "fake", except the reranker: its rules step is on unless chosen otherwise, because the retrieval check
showed it helps (K11: right document in the top 3 went from 60% to 85%), and vision, which sends photos to the chat
model ("llm") unless ADAPTERS__VISION=azure picks Azure AI Vision. The production startup guard refuses any
adapter with IS_FAKE = True.
"""
import importlib
from collections.abc import Callable
from dataclasses import dataclass

from app.core.redaction import RedactingLLM
from app.core.settings import Settings, get_settings

PORTS = ("llm", "embedder", "vectorstore", "guard", "blobstore", "notifier", "service_system", "reranker",
         "vision")
DEFAULT_ADAPTER = "fake"
DEFAULTS = {"reranker": "rules", "vision": "llm"}  # vision: the chat model reads photos until Azure AI Vision is chosen


class UnknownAdapterError(LookupError):
    pass


@dataclass(frozen=True)
class Entry:
    factory: Callable
    is_fake: bool


_explicit: dict[tuple[str, str], Entry] = {}
_instances: dict[tuple[str, str], object] = {}


def register(port: str, name: str, factory: Callable, *, is_fake: bool) -> None:
    """Explicit registration (used by tests and plugins). File convention needs no call."""
    _check_port(port)
    _explicit[(port, name)] = Entry(factory, is_fake)
    _instances.pop((port, name), None)


def unregister(port: str, name: str) -> None:
    _explicit.pop((port, name), None)
    _instances.pop((port, name), None)


def _check_port(port: str) -> None:
    if port not in PORTS:
        raise UnknownAdapterError(f"unknown port: {port}")


def _entry(port: str, name: str) -> Entry:
    _check_port(port)
    if (port, name) in _explicit:
        return _explicit[(port, name)]
    try:
        module = importlib.import_module(f"app.providers.{port}.{name}")
    except ModuleNotFoundError as exc:
        if exc.name == f"app.providers.{port}.{name}":
            raise UnknownAdapterError(f"no adapter '{name}' for port '{port}'") from exc
        raise
    return Entry(module.create, bool(getattr(module, "IS_FAKE", False)))


def selected(settings: Settings | None = None) -> dict[str, str]:
    """Adapter name chosen for every port."""
    settings = settings or get_settings()
    return {port: settings.adapters.get(port, DEFAULTS.get(port, DEFAULT_ADAPTER)) for port in PORTS}


def is_fake(port: str, name: str) -> bool:
    return _entry(port, name).is_fake


def get_adapter(port: str, settings: Settings | None = None):
    """The adapter selected by config. One shared instance per (port, name)."""
    name = selected(settings)[port]
    key = (port, name)
    if key not in _instances:
        entry = _entry(port, name)
        adapter = entry.factory()
        # the fake model never leaves the machine; a real one gets no e-mail addresses or phone numbers
        _instances[key] = RedactingLLM(adapter) if port == "llm" and not entry.is_fake else adapter
    return _instances[key]


def reset_instances() -> None:
    _instances.clear()
