"""stdlib scrypt password hashing, run off the event loop."""

import asyncio
import base64
import hashlib
import hmac
import secrets
from functools import lru_cache

# OWASP-listed scrypt parameter set that fits OpenSSL's default 32 MiB memory limit.
_N, _R, _P = 2**14, 8, 5


def _derive(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, dklen=32)


def _hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = _derive(password, salt, _N, _R, _P)
    encoded = (base64.b64encode(part).decode() for part in (salt, key))
    return "$".join(["scrypt", str(_N), str(_R), str(_P), *encoded])


def _verify(password: str, stored: str) -> bool:
    _, n, r, p, salt, key = stored.split("$")
    derived = _derive(password, base64.b64decode(salt), int(n), int(r), int(p))
    return hmac.compare_digest(derived, base64.b64decode(key))


@lru_cache
def _dummy_hash() -> str:
    return _hash(secrets.token_urlsafe(16))


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hash, password)


async def verify_password(password: str, stored: str | None) -> bool:
    """With no stored hash (unknown email) still do the work, so timing doesn't reveal it."""
    if stored is None:
        await asyncio.to_thread(lambda: _verify(password, _dummy_hash()))
        return False
    return await asyncio.to_thread(_verify, password, stored)
