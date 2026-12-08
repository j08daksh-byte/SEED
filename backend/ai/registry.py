"""Provider registry with explicit zero-spend free-tier eligibility verification."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

from backend.ai.base import AIProvider
from backend.ai.groq_provider import ALLOWED_FREE_MODELS, ENTERPRISE_ONLY_MODELS, GroqProvider
from backend.ai.openai_compat_provider import OpenAICompatibleProvider
from backend.config import Settings

ALLOWED_CEREBRAS_FREE_MODELS: tuple[str, ...] = ("llama-3.3-70b", "llama3.1-8b")


def verify_free_tier_eligibility(provider_name: str, model_name: str) -> tuple[bool, str]:
    """Fail closed unless provider and model are explicitly verified zero-spend eligible."""
    p = (provider_name or "").lower().strip()
    m = (model_name or "").strip()

    if p == "groq":
        if m in ENTERPRISE_ONLY_MODELS or m not in ALLOWED_FREE_MODELS:
            return False, f"Groq model '{m}' is outside verified free allowlist {ALLOWED_FREE_MODELS}."
        return True, "Verified Groq free-tier allowlist model"

    if p == "openrouter":
        if not m.endswith(":free"):
            return False, f"OpenRouter model '{m}' must end with ':free'."
        return True, "Verified OpenRouter ':free' model"

    if p == "ollama":
        base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
        host = (urlparse(base).hostname or "").lower()
        if host not in ("127.0.0.1", "localhost"):
            return False, f"Ollama endpoint '{base}' must be loopback-only."
        return True, "Local loopback Ollama runtime"

    if p == "cerebras":
        confirmed = os.getenv("CEREBRAS_FREE_TIER_CONFIRMED", "").lower() in ("1", "true", "yes")
        if not confirmed or m not in ALLOWED_CEREBRAS_FREE_MODELS:
            return False, "Cerebras requires CEREBRAS_FREE_TIER_CONFIRMED=true and an allowlisted model."
        return True, "Confirmed Cerebras free-tier model"

    return False, f"Unverified AI provider '{provider_name}' (fail-closed zero-spend policy)."


def verify_provider_mailbox_compliance(provider_name: str, settings: Settings) -> tuple[bool, str]:
    """
    Enforce Google API Services User Data Policy (Limited Use):
    Do not transmit restricted live Gmail data to external models unless
    zero-retention / no-training compliance is explicitly satisfied.
    """
    p = (provider_name or "").lower().strip()
    if p == "ollama":
        base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
        host = (urlparse(base).hostname or "").lower()
        if host in ("127.0.0.1", "localhost"):
            return True, "Local loopback Ollama runtime (no external mailbox transmission)."
        return False, "Non-loopback Ollama endpoint is not compliant for restricted Gmail data."

    confirmed = os.getenv("MILO_PROVIDER_NO_TRAINING_CONFIRMED", "false").lower() in ("1", "true", "yes")
    if p == "groq" and confirmed:
        return True, "Groq API no-training / zero-retention compliance verified."
    if p in ("openrouter", "cerebras") and confirmed:
        return True, f"{p} API no-training compliance confirmed."

    return (
        False,
        f"Google API Limited-Use compliance guard: external provider '{p}' cannot receive restricted live Gmail data "
        "until MILO_PROVIDER_NO_TRAINING_CONFIRMED=true is verified (or switch to local Ollama / Demo Mode).",
    )


def get_ai_provider(settings: Settings) -> AIProvider:
    """Select the configured or best verified zero-spend AI provider."""
    requested = (settings.ai_provider or "auto").lower().strip()

    if requested == "groq" or (requested == "auto" and settings.has_groq_key()):
        return GroqProvider(settings)

    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    openrouter_model = os.getenv("OPENROUTER_FREE_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
    if requested == "openrouter" or (requested == "auto" and openrouter_key and openrouter_model.endswith(":free")):
        return OpenAICompatibleProvider(
            provider_name="openrouter",
            base_url="https://openrouter.ai/api/v1",
            default_model=openrouter_model,
            api_key=openrouter_key,
            require_free_suffix=True,
        )

    cerebras_key = os.getenv("CEREBRAS_API_KEY", "").strip()
    cerebras_confirmed = os.getenv("CEREBRAS_FREE_TIER_CONFIRMED", "").lower() in ("1", "true", "yes")
    if requested == "cerebras" or (requested == "auto" and cerebras_key and cerebras_confirmed):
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

    return GroqProvider(settings)


def list_eligible_providers(settings: Settings) -> list[dict[str, Any]]:
    """Report actual zero-spend verification status (never blindly marking unverified providers free)."""
    or_model = os.getenv("OPENROUTER_FREE_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
    or_ok, _ = verify_free_tier_eligibility("openrouter", or_model)
    cb_model = os.getenv("CEREBRAS_MODEL", "llama-3.3-70b")
    cb_ok, _ = verify_free_tier_eligibility("cerebras", cb_model)
    groq_ok, _ = verify_free_tier_eligibility("groq", settings.default_model)
    ollama_model = os.getenv("OLLAMA_MODEL", "").strip()
    ol_ok, _ = verify_free_tier_eligibility("ollama", ollama_model) if ollama_model else (False, "Not configured")

    return [
        {"id": "groq", "configured": settings.has_groq_key(), "free_tier_verified": groq_ok, "default_model": settings.default_model},
        {"id": "openrouter", "configured": bool(os.getenv("OPENROUTER_API_KEY", "").strip()), "free_tier_verified": or_ok, "default_model": or_model},
        {"id": "cerebras", "configured": bool(os.getenv("CEREBRAS_API_KEY", "").strip()), "free_tier_verified": cb_ok, "default_model": cb_model},
        {"id": "ollama", "configured": bool(ollama_model), "free_tier_verified": ol_ok, "default_model": ollama_model or "llama3.2"},
    ]
