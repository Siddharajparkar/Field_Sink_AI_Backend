"""Who a tool call acts for. The MCP client (task 391, M2) sets this from the acting-as token before it calls a server.

    with acting_as(RlsContext.from_claims(claims)):
        ...call the tool...

Until a client sets it, a server acts as `anonymous`: it may read only public knowledge and write nothing.
That is the safe default: a forgotten context can never widen access.
"""
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from app.db.rls import RlsContext

ANONYMOUS = RlsContext(role="anonymous")
_current: ContextVar[RlsContext | None] = ContextVar("mcp_acting_as", default=None)


def current() -> RlsContext:
    return _current.get() or ANONYMOUS


@contextmanager
def acting_as(ctx: RlsContext) -> Iterator[RlsContext]:
    token = _current.set(ctx)
    try:
        yield ctx
    finally:
        _current.reset(token)
