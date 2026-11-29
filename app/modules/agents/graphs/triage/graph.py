"""triage graph shell (M3 replaces the nodes). Same build() signature for every graph."""
from app.modules.agents.nodes.shell import build_shell

NODES = ['classify', 'route']


def build(llm, checkpointer=None):
    return build_shell("triage", NODES, llm, checkpointer)
