"""LangGraph checkpointers: Postgres (real runs, saved progress) and memory (fast tests).

The Postgres tables live in schema app. Create them once with an admin login:
    DATABASE_URL=... python scripts/setup_checkpointer.py
"""
from contextlib import contextmanager
from urllib.parse import quote


def with_search_path(url: str, schema: str = "app") -> str:
    """Make the connection use `schema` by default, so checkpoint tables land in app."""
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}options={quote(f'-c search_path={schema}')}"


@contextmanager
def postgres_checkpointer(url: str, *, setup: bool = False):
    from langgraph.checkpoint.postgres import PostgresSaver

    with PostgresSaver.from_conn_string(with_search_path(url)) as saver:
        if setup:  # creating tables needs CREATE rights on schema app (admin login)
            saver.setup()
        yield saver


def memory_checkpointer():
    from langgraph.checkpoint.memory import MemorySaver

    return MemorySaver()
