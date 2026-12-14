"""Hash the staff demo password. Prefer the auth module's own hasher (seed.toml [demo_users].password_hasher)."""

from __future__ import annotations

import base64
import hashlib
import importlib
import os
from collections.abc import Callable
from typing import Any


def _scrypt_hasher(cfg: dict[str, Any]) -> Callable[[str], str]:
    n, r, p = cfg["scrypt_n"], cfg["scrypt_r"], cfg["scrypt_p"]

    def hash_password(password: str) -> str:
        salt = os.urandom(16)
        digest = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p)
        b64 = lambda b: base64.b64encode(b).decode()
        return f"scrypt${n}${r}${p}${b64(salt)}${b64(digest)}"

    return hash_password


def get_hasher(cfg: dict[str, Any]) -> Callable[[str], str]:
    target = cfg.get("password_hasher") or ""
    if not target:
        return _scrypt_hasher(cfg)
    module, _, func = target.partition(":")
    return getattr(importlib.import_module(module), func)


def demo_password(cfg: dict[str, Any]) -> str | None:
    return os.environ.get(cfg["password_env"]) or None
