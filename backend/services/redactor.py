"""Credential & secret redaction helper adapted from MILO core sanitization patterns."""

from __future__ import annotations

import re
from typing import Optional

CREDENTIAL_PATTERNS = [
    re.compile(r"\b(sk-or-[a-zA-Z0-9_\-]{16,})\b", re.IGNORECASE),
    re.compile(r"\b(sk-ant-[a-zA-Z0-9_\-]{20,})\b", re.IGNORECASE),
    re.compile(r"\b(sk-[a-zA-Z0-9_\-]{20,})\b", re.IGNORECASE),
    re.compile(r"\b(gsk_[a-zA-Z0-9_\-]{20,})\b"),
    re.compile(r"\b(csk-[a-zA-Z0-9_\-]{16,})\b", re.IGNORECASE),
    re.compile(r"\b(gh[pousr]_[0-9a-zA-Z]{20,})\b"),
    re.compile(r"\b(github_pat_[0-9a-zA-Z_]{20,})\b"),
    re.compile(r"\b(glpat-[0-9a-zA-Z_\-]{20,})\b"),
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),
    re.compile(r"\b(ASIA[0-9A-Z]{16})\b"),
    re.compile(r"\b(AIza[0-9A-Za-z_\-]{30,40})\b"),
    re.compile(r"-----BEGIN [A-Z0-9_\-\s]+PRIVATE KEY-----"),
    re.compile(r"-----END [A-Z0-9_\-\s]+PRIVATE KEY-----"),
    re.compile(r"\b(milo_[a-zA-Z0-9_\-]{20,})\b"),
    re.compile(r"(?i)(api[_-]?key|token|secret|password|bearer)\s*[:=]\s*[\"']?([a-zA-Z0-9_\-\.]{12,})[\"']?"),
]


def sanitize_text(text: Optional[str]) -> str:
    """Scrub potential credentials and API tokens from strings before storage or LLM dispatch."""
    if not text:
        return ""
    sanitized = str(text)
    for pattern in CREDENTIAL_PATTERNS:
        sanitized = pattern.sub("[REDACTED_CREDENTIAL]", sanitized)
    return sanitized


def contains_secret(text: Optional[str]) -> bool:
    if not text:
        return False
    return any(pattern.search(text) for pattern in CREDENTIAL_PATTERNS)
