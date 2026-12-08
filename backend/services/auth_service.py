"""Per-user HMAC-SHA256 session tokens & scrypt credential verification for production mode."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: str
    email: str
    auth_mode: str  # "local_token" | "user_bearer"
    jti: str = ""
    exp: int = 0


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=bytes.fromhex(salt_hex),
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt_hex, expected_hex = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        dk = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=16384,
            r=8,
            p=1,
            dklen=32,
        )
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_decode(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode((s + pad).encode("ascii"))


def issue_session_token(
    user_id: str,
    email: str,
    secret: str,
    ttl_seconds: int = 86400,
) -> str:
    now = int(time.time())
    header = _b64u_encode(json.dumps({"alg": "HS256", "typ": "MILO_JWT"}).encode("utf-8"))
    payload = _b64u_encode(
        json.dumps(
            {
                "sub": user_id,
                "email": email,
                "iat": now,
                "exp": now + ttl_seconds,
                "jti": uuid.uuid4().hex,
            }
        ).encode("utf-8")
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = _b64u_encode(hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_session_token(token: str, secret: str) -> Optional[AuthenticatedUser]:
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = _b64u_encode(
            hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        )
        if not hmac.compare_digest(sig_b64, expected_sig):
            return None
        payload = json.loads(_b64u_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        sub = str(payload.get("sub") or "").strip()
        email = str(payload.get("email") or "").strip()
        jti = str(payload.get("jti") or "").strip()
        exp = int(payload.get("exp") or 0)
        if not sub:
            return None
        return AuthenticatedUser(user_id=sub, email=email, auth_mode="user_bearer", jti=jti, exp=exp)
    except Exception:
        return None
