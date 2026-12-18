"""Database engine helper. The URL always comes from the environment, never from the repo."""
from sqlalchemy import Engine, create_engine, pool


def normalize_url(url: str) -> str:
    """Use the psycopg 3 driver."""
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def make_engine(url: str, *, pool_size: int = 0, max_overflow: int = 5, pool_timeout: int = 30,
                pool_recycle: int = 1800) -> Engine:
    """pool_size 0 (scripts, tests) opens one connection per use. The API passes a pool size.

    Row-level security stays safe on a pooled connection because the settings are transaction-local (rls.py).
    """
    if pool_size <= 0:
        return create_engine(normalize_url(url), poolclass=pool.NullPool)
    return create_engine(normalize_url(url), pool_size=pool_size, max_overflow=max_overflow,
                         pool_timeout=pool_timeout, pool_recycle=pool_recycle,
                         pool_pre_ping=True)  # a connection the server dropped is replaced, not handed out


def warm_pool(engine, size: int) -> int:
    """Open the pool's connections now, so that a wrong database shows at start and not at the first request."""
    connections = [engine.connect() for _ in range(max(size, 1))]
    for connection in connections:
        connection.close()  # back into the pool, still open
    return len(connections)
