"""intake graph shell (M5 replaces the nodes). Same build() signature for every graph."""
from app.modules.agents.nodes.shell import build_shell

NODES = ['collect', 'summarise']


def build(llm, checkpointer=None):
    return build_shell("intake", NODES, llm, checkpointer)
