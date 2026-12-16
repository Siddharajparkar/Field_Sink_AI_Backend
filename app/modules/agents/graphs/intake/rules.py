"""Ticket priority (task 314): fixed rules only. The model never decides a priority.

  a safety concern              -> P1, whatever else is known
  the fault code's severity     -> a level (svc.fault_codes.severity, mapped in config key intake.priority_rules)
  a short contract SLA, or the
  machine completely out of use -> raises that level by one (one step in total, never above P1)
"""
from dataclasses import dataclass

LEVELS = ("P1", "P2", "P3", "P4")
CONFIG_KEY = "intake.priority_rules"


@dataclass(frozen=True)
class Priority:
    level: str  # P1 to P4
    name: str  # the word svc.tickets.priority stores
    reasons: list[str]


def decide(rules: dict, *, severity: str | None, safety_risk: bool, full_outage: bool,
           response_hours: float | None) -> Priority:
    names = rules["level_names"]
    if safety_risk:
        return Priority("P1", names["P1"], ["safety concern"])
    level = rules["severity_levels"].get((severity or "").strip().lower())
    if level:
        reasons = [f"fault severity {severity}"]
    else:
        level, reasons = rules["unknown_severity_level"], ["no known fault severity"]
    raised_by = []
    if response_hours is not None and response_hours <= rules["sla_raise_max_hours"]:
        raised_by.append(f"contract response time {response_hours:g} h")
    if full_outage:
        raised_by.append("machine completely out of use")
    if raised_by:
        level = LEVELS[max(0, LEVELS.index(level) - 1)]
        reasons += raised_by
    return Priority(level, names[level], reasons)
