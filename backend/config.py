"""Configuration management for MILO Hackathon Edition backend."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent
DATA_DIR = BACKEND_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Load local .env if present (never commits secrets)
load_dotenv(BASE_DIR / ".env", override=False)


def _load_or_create_api_token() -> str:
    env_token = os.getenv("MILO_API_TOKEN", "").strip()
    if env_token:
        return env_token
    token_file = DATA_DIR / ".milo_token"
    if token_file.exists():
        saved = token_file.read_text(encoding="utf-8").strip()
        if saved:
            return saved
    token = f"milo_{secrets.token_urlsafe(32)}"
    token_file.write_text(token, encoding="utf-8")
    return token


@dataclass
class Settings:
    host: str = field(default_factory=lambda: os.getenv("MILO_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("MILO_PORT", "8788")))
    api_token: str = field(default_factory=_load_or_create_api_token)
    allowed_extension_ids: list[str] = field(
        default_factory=lambda: [
            item.strip()
            for item in os.getenv("MILO_ALLOWED_EXTENSION_IDS", "").split(",")
            if item.strip()
        ]
    )

    ai_provider: str = field(default_factory=lambda: os.getenv("MILO_AI_PROVIDER", "groq"))
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", "").strip())
    default_model: str = field(
        default_factory=lambda: os.getenv("MILO_DEFAULT_MODEL", "openai/gpt-oss-120b")
    )
    fallback_model: str = field(
        default_factory=lambda: os.getenv("MILO_FALLBACK_MODEL", "qwen/qwen3.8-27b")
    )
    vision_model: str = field(default_factory=lambda: os.getenv("MILO_VISION_MODEL", "").strip())

    google_client_id: str = field(default_factory=lambda: os.getenv("GOOGLE_CLIENT_ID", "").strip())
    google_client_secret: str = field(
        default_factory=lambda: os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    )
    google_redirect_uri: str = field(
        default_factory=lambda: os.getenv(
            "GOOGLE_REDIRECT_URI",
            "http://127.0.0.1:8788/api/v1/gmail/oauth/callback",
        )
    )

    demo_mode_default: bool = field(
        default_factory=lambda: os.getenv("MILO_DEMO_MODE", "true").lower() in ("1", "true", "yes")
    )

    db_path: Path = field(default_factory=lambda: DATA_DIR / "milo.db")
    gmail_credentials_path: Path = field(default_factory=lambda: DATA_DIR / "credentials.json")
    gmail_token_path: Path = field(default_factory=lambda: DATA_DIR / "gmail_token.json")

    def has_groq_key(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key != "your_groq_api_key_here")

    def has_gmail_oauth_client(self) -> bool:
        if self.gmail_credentials_path.exists():
            return True
        return bool(self.google_client_id and self.google_client_secret)

    def set_runtime_groq_key(self, key: str, persist_env: bool = True) -> None:
        cleaned = key.strip()
        self.groq_api_key = cleaned
        os.environ["GROQ_API_KEY"] = cleaned
        if persist_env:
            env_path = BASE_DIR / ".env"
            lines: list[str] = []
            if env_path.exists():
                lines = env_path.read_text(encoding="utf-8").splitlines()
            updated = False
            new_lines = []
            for line in lines:
                if line.startswith("GROQ_API_KEY="):
                    new_lines.append(f"GROQ_API_KEY={cleaned}")
                    updated = True
                else:
                    new_lines.append(line)
            if not updated:
                new_lines.append(f"GROQ_API_KEY={cleaned}")
            env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


settings = Settings()
