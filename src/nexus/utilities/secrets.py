"""Helpers for encrypting and decrypting short configuration secrets."""
from __future__ import annotations

from typing import Union

from cryptography.fernet import Fernet, InvalidToken


class SecretDecryptionError(RuntimeError):
    """Raised when an encrypted secret cannot be decrypted."""


def _ensure_bytes(value: Union[str, bytes]) -> bytes:
    if isinstance(value, bytes):
        return value
    return value.encode("utf-8")


def generate_key() -> str:
    """Generate a new Fernet key suitable for the credential store."""

    return Fernet.generate_key().decode("utf-8")


def encrypt_secret(secret: str, key: Union[str, bytes]) -> str:
    """Encrypt ``secret`` using the provided Fernet ``key``."""

    fernet = Fernet(_ensure_bytes(key))
    token = fernet.encrypt(secret.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_secret(token: str, key: Union[str, bytes]) -> str:
    """Decrypt ``token`` using ``key`` and return the clear text."""

    fernet = Fernet(_ensure_bytes(key))
    try:
        secret = fernet.decrypt(token.encode("utf-8"))
    except InvalidToken as exc:  # pragma: no cover - passthrough for tests
        raise SecretDecryptionError("Unable to decrypt secret with provided key") from exc
    return secret.decode("utf-8")

