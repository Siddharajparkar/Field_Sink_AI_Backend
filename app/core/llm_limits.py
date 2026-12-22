"""A cap on the length of the model's answer for the task now running (setting agents.max_output_tokens).

The agent runner sets it around each model call; the Azure adapter reads it. Kept here, below the domain modules, so
the adapter needs no import from them."""
from contextvars import ContextVar

output_cap: ContextVar[int | None] = ContextVar("llm_output_cap", default=None)
