"""Password hashing compatible with the staged demo-user seed loader.

The current locked dependency set has no Argon2 implementation. Scrypt is used here
without adding an unpinned runtime dependency; upgrading to Argon2 requires a reviewed
lockfile change and a hash-format migration.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os

_DEFAULT_N = 16384
_DEFAULT_R = 8
_DEFAULT_P = 1


def hash_password(password: str) -> str:
    if not isinstance(password, str) or len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")
    salt = os.urandom(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=_DEFAULT_N, r=_DEFAULT_R, p=_DEFAULT_P, dklen=32
    )
    enc = lambda value: base64.b64encode(value).decode("ascii")
    return f"scrypt${_DEFAULT_N}${_DEFAULT_R}${_DEFAULT_P}${enc(salt)}${enc(digest)}"


def verify_password(password: str, encoded: str | None) -> bool:
    if not password or not encoded:
        return False
    try:
        algorithm, n, r, p, salt_b64, digest_b64 = encoded.split("$", 5)
        if algorithm != "scrypt":
            return False
        salt = base64.b64decode(salt_b64, validate=True)
        expected = base64.b64decode(digest_b64, validate=True)
        actual = hashlib.scrypt(
            password.encode("utf-8"), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(expected)
        )
    except (ValueError, TypeError, UnicodeError):
        return False
    return hmac.compare_digest(actual, expected)
