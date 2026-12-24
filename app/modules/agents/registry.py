"""Graph registry. A new graph is a new folder under graphs/ plus ONE line in GRAPHS below.

Every graph module exposes build(llm, checkpointer=None) and returns a compiled LangGraph graph.
"""
import importlib

GRAPHS = {
    "intake": "app.modules.agents.graphs.intake.graph",
    "triage": "app.modules.agents.graphs.triage.graph",
    "assist": "app.modules.agents.graphs.assist.graph",
    "copilot": "app.modules.agents.graphs.copilot.graph",
    "finish_settle": "app.modules.agents.graphs.finish_settle.graph",
    "dispatch": "app.modules.agents.graphs.dispatch.graph",
    "rework": "app.modules.agents.graphs.rework.graph",
    "scope": "app.modules.agents.graphs.scope.graph",
}


class UnknownGraphError(LookupError):
    pass


def get_graph(name: str, llm=None, checkpointer=None, **kwargs):
    if name not in GRAPHS:
        raise UnknownGraphError(name)
    if llm is None:
        from app.providers import registry

        llm = registry.get_adapter("llm")
    return importlib.import_module(GRAPHS[name]).build(llm, checkpointer, **kwargs)
