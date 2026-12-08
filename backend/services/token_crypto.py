"""Authenticated Fernet encryption for per-user Gmail OAuth tokens at rest."""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken


def _derive_fernet_key(secret: str) -> bytes:
    """Derive a 32-byte URL-safe base64 Fernet key from the backend session secret."""
    if not secret:
        raise ValueError("Cannot derive token encryption key from empty secret.")
    digest = hashlib.sha256(f"milo-oauth-fernet-v1:{secret}".encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_token_json(raw_json: str, secret: str) -> bytes:
    f = Fernet(_derive_fernet_key(secret))
    return f.encrypt(raw_json.encode("utf-8"))


def decrypt_token_json(cipher_bytes: bytes, secret: str) -> str:
    f = Fernet(_derive_fernet_key(secret))
    try:
        return f.decrypt(cipher_bytes).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Failed to decrypt stored OAuth token.") from exc


def write_encrypted_token(path: Path, raw_json: str, secret: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encrypt_token_json(raw_json, secret))


def read_encrypted_token(path: Path, secret: str) -> str:
    return decrypt_token_json(path.read_bytes(), secret)
