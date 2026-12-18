"""`python -m app.modules.mock_sms`: run the mock service system on SERVICE_SYSTEM_HOST:SERVICE_SYSTEM_PORT."""
import os

import uvicorn

from app.core.settings import get_settings
from app.modules.mock_sms.api import from_environment

if __name__ == "__main__":
    if not get_settings().database_url:
        raise SystemExit("DATABASE_URL is not set")
    uvicorn.run(from_environment(), host=os.environ.get("SERVICE_SYSTEM_HOST", "127.0.0.1"),
                port=int(os.environ.get("SERVICE_SYSTEM_PORT", "8100")))
