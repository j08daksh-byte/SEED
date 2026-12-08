"""Unified capability registry for MILO Hackathon Edition."""

from __future__ import annotations

from typing import Any

from backend.ai.base import AIProvider
from backend.ai.registry import list_eligible_providers
from backend.config import Settings
from backend.services.gmail_service import GmailService


def get_capability_catalog(
    settings: Settings,
    ai_provider: AIProvider,
    gmail_service: GmailService,
) -> dict[str, Any]:
    caps = ai_provider.capabilities()
    gmail = gmail_service.get_status()
    return {
        "ai_provider": {
            "active": caps.provider_name,
            "configured": caps.configured,
            "default_model": caps.default_model,
            "supports_vision": caps.supports_vision,
            "eligible_providers": list_eligible_providers(settings),
        },
        "capabilities": [
            {
                "id": "multilingual_chat",
                "name": "English / Hindi / Hinglish Chat",
                "status": "ready" if caps.configured else "key_required",
                "tools": [],
                "permission_level": "READ_ONLY",
            },
            {
                "id": "milo_mail",
                "name": "MILO Mail (Gmail OAuth + Demo Sandbox)",
                "status": "live" if gmail["connected"] else ("demo" if gmail["demo_mode"] else "disconnected"),
                "tools": ["gmail_search", "gmail_read_thread", "gmail_create_draft", "gmail_propose_send", "gmail_modify_labels"],
                "permission_level": "CONSEQUENTIAL_MUTATION (confirmed)",
            },
            {
                "id": "milo_lens",
                "name": "MILO Lens (Readability + Active Tab DOM)",
                "status": "ready",
                "tools": [],
                "permission_level": "READ_ONLY (explicit capture)",
            },
            {
                "id": "milo_navigator",
                "name": "MILO Navigator (Bounded Search & Comparison)",
                "status": "ready",
                "tools": ["navigator_prepare_search", "navigator_compare_observed", "web_research_fetch"],
                "permission_level": "READ_ONLY",
            },
            {
                "id": "document_intelligence",
                "name": "PDF, CSV, Resume & Report Generation",
                "status": "ready",
                "tools": ["generate_briefing_document"],
                "permission_level": "SAFE_RESTRICTED_WRITE",
            },
            {
                "id": "calendar_assist",
                "name": "Calendar & Meeting Scheduling (.ics + Google Cal)",
                "status": "ready",
                "tools": ["calendar_prepare_event"],
                "permission_level": "SAFE_RESTRICTED_WRITE",
            },
            {
                "id": "daily_planning",
                "name": "Task Prioritization & Daily Execution Plan",
                "status": "ready",
                "tools": ["task_add", "task_daily_plan"],
                "permission_level": "SAFE_RESTRICTED_WRITE",
            },
            {
                "id": "form_assist",
                "name": "Website Form Assistance (Human-Confirmed Fill)",
                "status": "ready",
                "tools": ["form_fill_assist"],
                "permission_level": "CONSEQUENTIAL_MUTATION (confirmed)",
            },
            {
                "id": "contextual_memory",
                "name": "Persistent SQLite FTS5 Contextual Memory",
                "status": "ready",
                "tools": ["memory_search", "memory_save_note"],
                "permission_level": "SAFE_RESTRICTED_WRITE",
            },
            {
                "id": "voice_io",
                "name": "Web Speech Voice Input & Spoken Output",
                "status": "ready",
                "tools": [],
                "permission_level": "READ_ONLY",
            },
        ],
    }
