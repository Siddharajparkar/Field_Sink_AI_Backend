"""App settings. The profile (dev, test, production) comes from the APP_PROFILE env var.

Nested values use a double underscore: ADAPTERS__LLM=azure
"""
from functools import lru_cache
from typing import Literal

from fastapi import Request
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_nested_delimiter="__", env_ignore_empty=True)

    app_profile: Literal["dev", "test", "production"] = "dev"
    log_level: str = "INFO"
    # Names only here; real values live in the environment, never in the repo.
    database_url: str | None = None
    # Connection pool of one API process. Keep (size + overflow) x processes below the server's connection limit.
    db_pool_size: int = 5
    db_max_overflow: int = 5
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800
    # The ingest database login, the only one that may write the knowledge tables (publishing a resolved case).
    database_url_ingest: str | None = None
    # Folder of the ingestion repository. Empty means: look for it next to this repository.
    ingestion_dir: str | None = None
    allow_fixtures: bool = False  # tests only: routes answer from fixtures/ when there is no database
    # Which adapter each port uses. Missing means "fake" (refused in production).
    adapters: dict[str, str] = {}
    # Secret used to sign login tokens. Required in production; random per process otherwise.
    jwt_secret: str | None = None
    # Browser origins allowed to call the API (the frontend). JSON list in the env var, for example
    # CORS_ORIGINS=["https://app.example.com"]. Unset means: the Vite dev server in dev and test, nothing in production.
    cors_origins: list[str] | None = None
    config_registry_path: str = "config/registry.yaml"
    frontend_dist: str | None = None
    # Run the job worker inside the API process (local one-command run). Production starts it on its own.
    run_worker: bool = False
    # Shared secret that signs the ticket.created webhook (name only; the value lives in the environment).
    ticket_webhook_secret: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


def request_settings(request: Request) -> Settings:
    return request.app.state.settings
