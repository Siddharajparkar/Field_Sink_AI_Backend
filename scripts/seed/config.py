"""Load scripts/seed/seed.toml. Every path in it is relative to the backend repo root."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = Path(__file__).with_name("seed.toml")


@dataclass(frozen=True)
class Step:
    name: str
    task: str
    file: str
    order: tuple[str, ...]
    required: frozenset[str]
    optional: frozenset[str]


@dataclass(frozen=True)
class SeedConfig:
    raw: dict[str, Any]
    root: Path

    @property
    def fixtures_dir(self) -> Path:
        return self.root / self.raw["fixtures"]["dir"]

    @property
    def eval_dir(self) -> Path:
        return self.root / self.raw["fixtures"]["eval_dir"]

    @property
    def attachments_dir(self) -> Path:
        return self.root / self.raw["fixtures"]["attachments_dir"]

    @property
    def steps(self) -> list[Step]:
        out = []
        for name, s in self.raw["steps"].items():
            order = tuple(s["order"])
            required, optional = frozenset(s["required"]), frozenset(s["optional"])
            if set(order) != required | optional:
                raise ValueError(f"seed.toml step {name}: 'order' must list exactly the required + optional tables")
            out.append(Step(name, str(s["task"]), s["file"], order, required, optional))
        return out

    def step(self, name: str) -> Step:
        for s in self.steps:
            if s.name == name:
                return s
        raise KeyError(f"unknown seed step {name!r}; known: {[s.name for s in self.steps]}")

    def database_url(self) -> str:
        env = self.raw["database"]["url_env"]
        url = os.environ.get(env)
        if not url:
            raise SystemExit(f"Set {env} to the PostgreSQL connection string (migrator role).")
        return url

    def source_dir(self, override: str | None = None) -> Path:
        value = override or os.environ.get(self.raw["source"]["dir_env"])
        if not value:
            raise SystemExit(f"Pass --source or set {self.raw['source']['dir_env']} to the dataset folder.")
        path = Path(value).resolve()
        if not (path / "csv" / "svc").is_dir():
            raise SystemExit(f"{path} does not look like the FieldServe dataset (no csv/svc folder).")
        return path


def load_config(path: Path = CONFIG_PATH, root: Path = REPO_ROOT) -> SeedConfig:
    with path.open("rb") as fh:
        return SeedConfig(tomllib.load(fh), root)
