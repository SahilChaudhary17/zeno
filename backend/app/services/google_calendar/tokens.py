"""Refresh tokens are stored encrypted (Fernet: AES-128-CBC with an HMAC), with the key from
config, so a copy of the database alone can't read anyone's calendar."""

from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from app.configs.settings import get_settings


class TokenKeyError(Exception):
    """No key, a malformed key, or a token sealed with another key."""


@lru_cache
def _box(key: str) -> Fernet:
    try:
        return Fernet(key.encode())
    except ValueError as exc:
        raise TokenKeyError("TOKEN_ENCRYPTION_KEY is not a Fernet key") from exc


def _current() -> Fernet:
    key = get_settings().token_encryption_key
    if not key:
        raise TokenKeyError("TOKEN_ENCRYPTION_KEY is not set")
    return _box(key)


def configured() -> bool:
    try:
        _current()
    except TokenKeyError:
        return False
    return True


def seal(token: str) -> str:
    return _current().encrypt(token.encode()).decode()


def unseal(sealed: str) -> str:
    try:
        return _current().decrypt(sealed.encode()).decode()
    except InvalidToken as exc:
        raise TokenKeyError("token sealed with another key") from exc
