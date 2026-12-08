"""Provider registry for swapping AI backends without modifying MILO logic."""

from __future__ import annotations

from backend.ai.base import AIProvider
from backend.ai.groq_provider import GroqProvider
from backend.config import Settings


def get_ai_provider(settings: Settings) -> AIProvider:
    provider_key = (settings.ai_provider or "groq").lower().strip()
    if provider_key == "groq":
        return GroqProvider(settings)
    # Default safe fallback to Groq adapter if an unknown provider name is configured
    return GroqProvider(settings)
