"""Shared LangGraph state (task 171). Every graph's state starts from BaseState.

A graph adds its own keys by subclassing, for example:
    class IntakeState(BaseState, total=False):
        slots: dict
"""
from typing import TypedDict


class BaseState(TypedDict, total=False):
    ticket_id: str  # the ticket the run is about, when there is one
    input: str  # what came in (customer text, job payload summary)
    output: str  # the last answer a node produced
    path: list[str]  # node names in the order they ran (easy to assert in tests)