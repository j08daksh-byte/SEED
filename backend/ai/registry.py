"""Provider registry with automatic zero-spend eligible provider selection."""

from __future__ import annotations

import os
from typing import Any

from backend.ai.base import AIProvider
from backend.ai.groq_provider import GroqProvider
from backend.ai.openai_compat_provider import OpenAICompatibleProvider
from backend.config import Settings


def get_ai_provider(settings: Settings) -> AIProvider:
    """Select the configured or best available eligible zero-spend AI provider."""
    requested = (settings.ai_provider or "auto").lower().strip()

    if requested == "groq" or (requested == "auto" and settings.has_groq_key()):
        return GroqProvider(settings)

    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if requested == "openrouter" or (requested == "auto" and openrouter_key):
        return OpenAICompatibleProvider(
            provider_name="openrouter",
            base_url="https://openrouter.ai/api/v1",
            default_model=os.getenv("OPENROUTER_FREE_MODEL", "meta-llama/llama-3.3-70b-instruct:free"),
            api_key=openrouter_key,
            require_free_suffix=True,
        )

    cerebras_key = os.getenv("CEREBRAS_API_KEY", "").strip()
    if requested == "cerebras" or (requested == "auto" and cerebras_key):
        return OpenAICompatibleProvider(
            provider_name="cerebras",
            base_url="https://api.cerebras.ai/v1",
            default_model=os.getenv("CEREBRAS_MODEL", "llama-3.3-70b"),
            api_key=cerebras_key,
        )

    if requested == "ollama":
        return OpenAICompatibleProvider(
            provider_name="ollama",
            base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
            default_model=os.getenv("OLLAMA_MODEL", "llama3.2"),
        )

    # Default to GroqProvider (reports clear onboarding prompt if GROQ_API_KEY is missing)
    return GroqProvider(settings)


def list_eligible_providers(settings: Settings) -> list[dict[str, Any]]:
    """Report which zero-spend providers are configured and eligible."""
    return [
        {"id": "groq", "configured": settings.has_groq_key(), "free_tier": True, "default_model": settings.default_model},
        {"id": "openrouter", "configured": bool(os.getenv("OPENROUTER_API_KEY", "").strip()), "free_tier": True, "default_model": "meta-llama/llama-3.3-70b-instruct:free"},
        {"id": "cerebras", "configured": bool(os.getenv("CEREBRAS_API_KEY", "").strip()), "free_tier": True, "default_model": "llama-3.3-70b"},
        {"id": "ollama", "configured": bool(os.getenv("OLLAMA_MODEL", "").strip()), "free_tier": True, "default_model": os.getenv("OLLAMA_MODEL", "llama3.2")},
    ]
