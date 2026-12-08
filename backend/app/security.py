"""Hash de contraseñas (scrypt, stdlib) y tokens firmados HMAC con expiración.
Decisión pendiente (DECISIONS D-07): reemplazar el token propio por una biblioteca JWT auditada antes de producción."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time


def hash_password(pw: str, *, n: int = 2**14) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=n, r=8, p=1, dklen=32)
    return f"scrypt${n}${base64.b64encode(salt).decode()}${base64.b64encode(h).decode()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, n, salt, h = stored.split("$")
        calc = hashlib.scrypt(pw.encode(), salt=base64.b64decode(salt), n=int(n), r=8, p=1, dklen=32)
        return hmac.compare_digest(calc, base64.b64decode(h))
    except (ValueError, TypeError, KeyError, OverflowError, AttributeError):
        return False


def _b(x: bytes) -> str: return base64.urlsafe_b64encode(x).rstrip(b"=").decode()
def _ub(s: str) -> bytes: return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def make_token(secret: str, sub: str, store_id: str, role: str, ttl: int = 3600, now: float | None = None) -> str:
    body = _b(json.dumps({"sub": sub, "store": store_id, "role": role, "exp": int((now or time.time()) + ttl)}).encode())
    return f"{body}.{_b(hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest())}"


def read_token(secret: str, token: str, now: float | None = None) -> dict | None:
    try:
        body, sig = token.split(".")
        if not hmac.compare_digest(_b(hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest()), sig):
            return None
        data = json.loads(_ub(body))
        return data if data["exp"] > (now or time.time()) else None
    except (ValueError, TypeError, KeyError, OverflowError, AttributeError):
        return None
