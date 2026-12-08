"""Configuration & production startup validation for MILO."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = BASE_DIR / "backend" / "data"

load_dotenv(BASE_DIR / ".env", override=False)


def _resolve_data_dir() -> Path:
    custom = os.getenv("MILO_DATA_DIR", "").strip()
    target = Path(custom) if custom else DEFAULT_DATA_DIR
    target.mkdir(parents=True, exist_ok=True)
    return target


DATA_DIR = _resolve_data_dir()


def _load_or_create_api_token() -> str:
    env_token = os.getenv("MILO_API_TOKEN", "").strip()
    if env_token:
        return env_token
    if os.getenv("MILO_ENV", "local").lower().strip() == "production":
        return ""
    token_file = DATA_DIR / ".milo_token"
    if token_file.exists():
        saved = token_file.read_text(encoding="utf-8").strip()
        if saved:
            return saved
    token = f"milo_{secrets.token_urlsafe(32)}"
    token_file.write_text(token, encoding="utf-8")
    return token


def _load_or_create_session_secret() -> str:
    env_secret = os.getenv("MILO_SESSION_SECRET", "").strip()
    if env_secret:
        return env_secret
    if os.getenv("MILO_ENV", "local").lower().strip() == "production":
        return ""
    sec_file = DATA_DIR / ".milo_session_secret"
    if sec_file.exists():
        saved = sec_file.read_text(encoding="utf-8").strip()
        if saved:
            return saved
    sec = secrets.token_urlsafe(48)
    sec_file.write_text(sec, encoding="utf-8")
    return sec


@dataclass
class Settings:
    env: str = field(default_factory=lambda: os.getenv("MILO_ENV", "local").lower().strip())
    host: str = field(default_factory=lambda: os.getenv("MILO_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("PORT") or os.getenv("MILO_PORT", "8788")))
    public_base_url: str = field(
        default_factory=lambda: os.getenv("MILO_PUBLIC_BASE_URL", "http://127.0.0.1:8788").rstrip("/")
    )
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "").strip())
    allow_ephemeral_storage: bool = field(
        default_factory=lambda: os.getenv("MILO_ALLOW_EPHEMERAL_STORAGE", "false").lower() in ("1", "true", "yes")
    )

    api_token: str = field(default_factory=_load_or_create_api_token)
    session_secret: str = field(default_factory=_load_or_create_session_secret)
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

    data_dir: Path = field(default_factory=lambda: DATA_DIR)
    db_path: Path = field(default_factory=lambda: DATA_DIR / "milo.db")
    gmail_credentials_path: Path = field(default_factory=lambda: DATA_DIR / "credentials.json")
    gmail_token_path: Path = field(default_factory=lambda: DATA_DIR / "gmail_token.json")

    def is_production(self) -> bool:
        return self.env == "production"

    def has_groq_key(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key != "your_groq_api_key_here")

    def has_gmail_oauth_client(self) -> bool:
        if self.gmail_credentials_path.exists():
            return True
        return bool(self.google_client_id and self.google_client_secret)

    def validate_production_startup(self) -> list[str]:
        """Fail closed if production environment lacks required security or persistence settings."""
        if not self.is_production():
            return []
        errors: list[str] = []
        if not self.public_base_url.startswith("https://"):
            errors.append("MILO_PUBLIC_BASE_URL must start with https:// in production.")
        if "localhost" in self.public_base_url or "127.0.0.1" in self.public_base_url:
            errors.append("MILO_PUBLIC_BASE_URL must not reference localhost/127.0.0.1 in production.")
        if len(self.session_secret) < 32:
            errors.append("MILO_SESSION_SECRET must be at least 32 characters in production.")
        if not self.allowed_extension_ids:
            errors.append("MILO_ALLOWED_EXTENSION_IDS must explicitly list authorized extension ID(s) in production.")
        if self.database_url.lower().startswith(("postgres://", "postgresql://")):
            errors.append(
                "DATABASE_URL is set to PostgreSQL, but this backend initializes SQLite (backend/db.py). "
                "Unset DATABASE_URL and mount a durable disk at MILO_DATA_DIR, or wire a PostgreSQL driver before deploying."
            )
        elif self.allow_ephemeral_storage or not os.getenv("MILO_DATA_DIR", "").strip():
            errors.append(
                "Production requires durable persistent storage via MILO_DATA_DIR on a mounted disk "
                "(ephemeral container storage is blocked in production)."
            )
        if self.has_gmail_oauth_client() and not self.google_redirect_uri.startswith("https://"):
            errors.append("GOOGLE_REDIRECT_URI must use https:// in production.")
        return errors

    def set_runtime_groq_key(self, key: str, persist_env: bool = True) -> None:
        cleaned = key.strip()
        self.groq_api_key = cleaned
        os.environ["GROQ_API_KEY"] = cleaned
        if persist_env and not self.is_production():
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
