"""Builds a graph shell: a straight line of nodes, each asking the LLM port once.

Real graphs replace this with their own nodes. The shell proves the frame works:
LangGraph state, the checkpointer, the LLM port (a Fake in tests) and the step tracer.
"""
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

ShellState = BaseState  # kept so old imports still work


def build_shell(graph_name: str, node_names: list[str], llm, checkpointer: Any = None):
    llm = metered(llm)  # counts tokens per node (task 171)

    def make_node(node_name: str):
        def node(state: ShellState) -> ShellState:
            reply = llm.complete([
                {"role": "system", "content": f"{graph_name}:{node_name}"},
                {"role": "user", "content": state.get("input", "")},
            ])
            return {"output": reply.text, "path": [*state.get("path", []), node_name]}

        return node

    graph = StateGraph(ShellState)
    previous = START
    for name in node_names:
        graph.add_node(name, traced(name, make_node(name)))
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    return graph.compile(checkpointer=checkpointer)