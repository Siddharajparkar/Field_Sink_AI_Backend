"""Loads versioned system prompts for agent graph nodes."""

from pathlib import Path
from typing import Any

import yaml

PROMPTS_PATH = Path(__file__).resolve().parents[3] / "prompts" / "agents.yaml"


def load_agent_prompts(path: Path = PROMPTS_PATH) -> tuple[str, dict[str, dict[str, str]]]:
    data: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("version"), str) or not data["version"]:
        raise TypeError(f"{path} must define a non-empty string prompt version")
    graphs = data.get("graphs")
    if not isinstance(graphs, dict):
        raise TypeError(f"{path} must define a graphs mapping")
    for graph, nodes in graphs.items():
        if not isinstance(nodes, dict) or not all(isinstance(prompt, str) and prompt for prompt in nodes.values()):
            raise TypeError(f"{path}: prompts for {graph} must be non-empty strings")
    return data["version"], graphs
