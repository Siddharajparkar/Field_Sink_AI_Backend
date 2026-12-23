"""Job type registry, read from contracts/jobs.yaml (contract C9).

A new job type is ONE handler file app/jobs/handlers/<type>.py (with handle(payload)) plus ONE entry in jobs.yaml.
"""
import importlib
from functools import lru_cache
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

JOBS_FILE = Path(__file__).resolve().parents[2] / "contracts" / "jobs.yaml"


class UnknownJobTypeError(LookupError):
    pass


class InvalidPayloadError(ValueError):
    pass


@lru_cache
def job_types() -> dict[str, dict]:
    return yaml.safe_load(JOBS_FILE.read_text(encoding="utf-8"))["jobs"]


def validate_payload(job_type: str, payload: dict) -> None:
    if job_type not in job_types():
        raise UnknownJobTypeError(job_type)
    errors = list(Draft202012Validator(job_types()[job_type]["payload"]).iter_errors(payload))
    if errors:
        raise InvalidPayloadError(f"{job_type}: {errors[0].message}")


def handler_for(job_type: str):
    """The handle(payload) function in app/jobs/handlers/<type>.py, or None if the file is missing."""
    if job_type not in job_types():
        raise UnknownJobTypeError(job_type)
    try:
        return importlib.import_module(f"app.jobs.handlers.{job_type}").handle
    except ModuleNotFoundError as exc:
        if exc.name == f"app.jobs.handlers.{job_type}":
            return None
        raise 
