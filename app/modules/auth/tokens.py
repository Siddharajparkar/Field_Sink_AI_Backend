"""M2 token issuance adapter using the M1 signing-secret and verification foundation.

Adds a unique JWT ID because the shared M1 helper currently emits no jti; without it,
two same-second refresh tokens for one user can be byte-identical and rotation is unsafe.
"""

from datetime import timedelta
from uuid import uuid4

import jwt

from app.core.security import Claims, signing_secret
from app.core.settings import Settings


def make_auth_token(settings: Settings, claims: Claims, kind: str, lifetime: timedelta) -> str:
    from datetime import UTC, datetime

    payload = {
        "sub": claims.sub,
        "role": claims.role,
        "name": claims.name,
        "typ": kind,
        "exp": datetime.now(UTC) + lifetime,
        "jti": uuid4().hex,
    }
    return jwt.encode(payload, signing_secret(settings), algorithm="HS256")
