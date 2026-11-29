"""Database engine helper. The URL always comes from the environment, never from the repo."""
from sqlalchemy import Engine, create_engine, pool


def normalize_url(url: str) -> str:
    """Use the psycopg 3 driver."""
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def make_engine(url: str) -> Engine:
    return create_engine(normalize_url(url), poolclass=pool.NullPool)
