"""JSON logging: one JSON object per line, easy to search later."""
import json
import logging
from datetime import UTC, datetime

from app.core.redaction import redact_contact


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_contact(record.getMessage()),
        }
        if record.exc_info:
            payload["exception"] = redact_contact(self.formatException(record.exc_info))
        return json.dumps(payload)


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
