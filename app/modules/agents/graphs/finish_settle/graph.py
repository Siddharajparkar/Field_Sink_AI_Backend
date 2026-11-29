"""finish_settle graph shell (M3 replaces the nodes). Same build() signature for every graph."""
from app.modules.agents.nodes.shell import build_shell

NODES = ['draft_log', 'settle']


def build(llm, checkpointer=None):
    return build_shell("finish_settle", NODES, llm, checkpointer)
