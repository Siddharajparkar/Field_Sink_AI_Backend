"""Reads config/registry.yaml (contract C5) and checks values against it."""
import json
from dataclasses import dataclass
from pathlib import Path

import yaml

TYPES = {"number": (int, float), "integer": (int,), "string": (str,), "boolean": (bool,),
         "object": (dict,), "array": (list,)}


class UnknownKeyError(KeyError):
    pass


class InvalidValueError(ValueError):
    pass


class ConfigNotSetError(LookupError):
    """The key has no default in the registry (TODO-M1) and nobody has set it yet."""


@dataclass(frozen=True)
class KeySpec:
    key: str
    type: str
    default: object
    owner: str
    min: float | None = None
    max: float | None = None
    todo: str | None = None
    developer_only: bool = False  # set in the server's environment, never through the API

    @property
    def env_name(self) -> str:
        """agents.mini_model -> AGENTS__MINI_MODEL"""
        return self.key.upper().replace(".", "__")


def load_registry(path: str | Path) -> dict[str, KeySpec]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {k: KeySpec(key=k, type=v["type"], default=v.get("default"), owner=v["owner"],
                       min=v.get("min"), max=v.get("max"), todo=v.get("todo"),
                       developer_only=v.get("developer_only", False))
            for k, v in data["keys"].items()}


def parse_env(spec: KeySpec, raw: str):
    """A value written as text in the environment, checked like any other value."""
    try:
        value = raw if spec.type == "string" else json.loads(raw)
    except ValueError:
        raise InvalidValueError(f"{spec.env_name}: expected {spec.type}") from None
    validate_value(spec, value)
    return value


def validate_value(spec: KeySpec, value) -> None:
    if value is None:
        raise InvalidValueError(f"{spec.key}: value cannot be null")
    # bool is a subclass of int in Python: do not let True pass as a number
    if isinstance(value, bool) != (spec.type == "boolean") or not isinstance(value, TYPES[spec.type]):
        raise InvalidValueError(f"{spec.key}: expected {spec.type}")
    if spec.type in ("number", "integer"):
        if spec.min is not None and value < spec.min:
            raise InvalidValueError(f"{spec.key}: below minimum {spec.min}")
        if spec.max is not None and value > spec.max:
            raise InvalidValueError(f"{spec.key}: above maximum {spec.max}")
