"""Reads config/registry.yaml (contract C5) and checks values against it."""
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


def load_registry(path: str | Path) -> dict[str, KeySpec]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {k: KeySpec(key=k, type=v["type"], default=v.get("default"), owner=v["owner"],
                       min=v.get("min"), max=v.get("max"), todo=v.get("todo"))
            for k, v in data["keys"].items()}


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
