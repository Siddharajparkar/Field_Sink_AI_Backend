"""Ticket state engine (task 170). The rules come from spec/states.yaml (contract C4); nothing is written here."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

SPEC_PATH = Path(__file__).resolve().parents[3] / "spec" / "states.yaml"


class InvalidTransition(ValueError):
    """The move is not in the spec, or this actor may not make it."""


@dataclass(frozen=True)
class Spec:
    initial: str
    terminal: frozenset[str]
    states: frozenset[str]
    transitions: tuple[tuple[str, str, frozenset[str]], ...]


@lru_cache
def load_spec(path: Path = SPEC_PATH) -> Spec:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Spec(
        initial=raw["initial"],
        terminal=frozenset(raw["terminal"]),
        states=frozenset(s["name"] for s in raw["states"]),
        transitions=tuple((t["from"], t["to"], frozenset(t["by"])) for t in raw["transitions"]),
    )


def check_spec(spec: Spec) -> list[str]:
    """Return the problems in a spec: unknown states, dead ends, unreachable states, moves out of a terminal."""
    problems: list[str] = []
    for src, dst, _ in spec.transitions:
        for name in (src, dst):
            if name not in spec.states:
                problems.append(f"unknown state {name}")
        if src in spec.terminal:
            problems.append(f"move out of terminal state {src}")
    sources = {t[0] for t in spec.transitions}
    problems += [f"dead end: {s}" for s in sorted(spec.states - spec.terminal - sources)]
    seen, todo = {spec.initial}, [spec.initial]
    while todo:
        now = todo.pop()
        for src, dst, _ in spec.transitions:
            if src == now and dst not in seen:
                seen.add(dst)
                todo.append(dst)
    problems += [f"unreachable: {s}" for s in sorted(spec.states - seen)]
    problems += [f"terminal state {s} is not reachable" for s in sorted(spec.terminal - seen)]
    return problems


def next_states(current: str, actor: str, spec: Spec | None = None) -> list[str]:
    spec = spec or load_spec()
    return sorted({dst for src, dst, by in spec.transitions if src == current and actor in by})


def can_move(current: str, target: str, actor: str, spec: Spec | None = None) -> bool:
    return target in next_states(current, actor, spec)


def move(current: str, target: str, actor: str, spec: Spec | None = None) -> str:
    """Return the new state or raise InvalidTransition. `actor` is customer, engineer, lead, admin or system."""
    spec = spec or load_spec()
    if current not in spec.states:
        raise InvalidTransition(f"Unknown state: {current}")
    if current in spec.terminal:
        raise InvalidTransition(f"{current} is final")
    if not can_move(current, target, actor, spec):
        raise InvalidTransition(f"{actor} cannot move a ticket from {current} to {target}")
    return target


def load_spec_raw() -> dict:
    """The spec as written (state names keep their file order; used by the lead board)."""
    return yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))
