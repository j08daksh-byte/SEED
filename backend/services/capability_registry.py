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
    user_id: str = "local_default",
) -> dict[str, Any]:
    caps = ai_provider.capabilities()
    gmail = gmail_service.get_status(user_id=user_id)
    active_model = settings.default_model
    try:
        active_model = gmail_service.db.get_user_setting(user_id, "active_model") or caps.default_model
    except Exception:
        active_model = caps.default_model
    return {
        "ai_provider": {
            "active": caps.provider_name,
            "configured": caps.configured,
            "default_model": active_model,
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
                "example_prompt": "Explain this concept simply in Hinglish with 3 actionable takeaways.",
            },
            {
                "id": "milo_mail",
                "name": "MILO Mail (Gmail OAuth + Demo Sandbox)",
                "status": "live" if gmail["connected"] else ("demo" if gmail["demo_mode"] else "disconnected"),
                "tools": ["gmail_search", "gmail_read_thread", "gmail_create_draft", "gmail_propose_send", "gmail_modify_labels"],
                "permission_level": "CONSEQUENTIAL_MUTATION (confirmed)",
                "example_prompt": "Check my important emails, deadlines, and draft replies for confirmation.",
            },
            {
                "id": "milo_lens",
                "name": "MILO Lens (Readability + Active Tab DOM)",
                "status": "ready",
                "tools": [],
                "permission_level": "READ_ONLY (explicit capture)",
                "example_prompt": "Analyze the active captured page, summarize key facts, and highlight next steps.",
            },
            {
                "id": "milo_navigator",
                "name": "MILO Navigator (Bounded Search & Comparison)",
                "status": "ready",
                "tools": ["navigator_prepare_search", "navigator_compare_observed", "web_research_fetch"],
                "permission_level": "READ_ONLY",
                "example_prompt": "Amazon par ₹1500 ke andar best power bank find karo and compare top options.",
            },
            {
                "id": "document_intelligence",
                "name": "PDF, CSV, Resume & Report Generation",
                "status": "ready",
                "tools": ["generate_briefing_document"],
                "permission_level": "SAFE_RESTRICTED_WRITE",
                "example_prompt": "Generate a downloadable PDF briefing summarizing our discussion and next actions.",
            },
            {
                "id": "calendar_assist",
                "name": "Calendar & Meeting Scheduling (.ics + Google Cal)",
                "status": "ready",
                "tools": ["calendar_prepare_event"],
                "permission_level": "SAFE_RESTRICTED_WRITE",
                "example_prompt": "Kal subah 11 baje 45 minute ki product review meeting schedule kar do (.ics).",
            },
            {
                "id": "daily_planning",
                "name": "Task Prioritization & Daily Execution Plan",
                "status": "ready",
                "tools": ["task_add", "task_daily_plan"],
                "permission_level": "SAFE_RESTRICTED_WRITE",
                "example_prompt": "Build my prioritized P0-P3 daily execution plan for today.",
            },
            {
                "id": "form_assist",
                "name": "Website Form Assistance (Human-Confirmed Fill)",
                "status": "ready",
                "tools": ["form_fill_assist"],
                "permission_level": "CONSEQUENTIAL_MUTATION (confirmed)",
                "example_prompt": "Inspect the visible non-password fields on this page and suggest a reviewed fill.",
            },
            {
                "id": "contextual_memory",
                "name": "Persistent SQLite FTS5 Contextual Memory",
                "status": "ready",
                "tools": ["memory_search", "memory_save_note"],
                "permission_level": "SAFE_RESTRICTED_WRITE",
                "example_prompt": "Remember my role focus and check saved notes before answering.",
            },
            {
                "id": "voice_io",
                "name": "Web Speech Voice Input & Spoken Output",
                "status": "ready",
                "tools": [],
                "permission_level": "READ_ONLY",
                "example_prompt": "Give me a concise 3-bullet spoken summary I can listen to.",
            },
        ],
    }
