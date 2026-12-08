"""Measure genuine MILO latency, tool execution, and manual-step savings for Finale reporting."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402
from backend.config import settings  # noqa: E402
from backend.main import app, db  # noqa: E402


def _parse_sse(raw_text: str) -> dict:
    tools = []
    cards = []
    done_data = {}
    err_data = None
    delta_chars = 0
    for block in raw_text.split("\n\n"):
        lines = block.strip().splitlines()
        if not lines:
            continue
        ev_name = ""
        ev_data = ""
        for ln in lines:
            if ln.startswith("event:"):
                ev_name = ln.split(":", 1)[1].strip()
            elif ln.startswith("data:"):
                ev_data += ln.split(":", 1)[1].strip()
        if not ev_data:
            continue
        payload = json.loads(ev_data)
        if ev_name == "tool_result":
            tools.append({"name": payload.get("name"), "ok": payload.get("ok"), "summary": payload.get("summary")})
        elif ev_name == "card":
            cards.append(payload.get("type"))
        elif ev_name == "delta":
            delta_chars += len(payload.get("text") or "")
        elif ev_name == "done":
            done_data = payload
        elif ev_name == "error":
            err_data = payload
    return {"tools": tools, "cards": cards, "done": done_data, "error": err_data, "delta_chars": delta_chars}


def run_benchmark():
    headers = {"X-MILO-Token": settings.api_token}
    scenarios = [
        {
            "name": "1_hinglish_fast_path_greeting",
            "payload": {"message": "Namaste MILO kaise ho?", "language_pref": "hinglish"},
        },
        {
            "name": "2_mail_triage_and_reply_draft",
            "payload": {
                "message": "Check my inbox for unread urgent deadlines or interview threads and draft a confirmation reply to Ananya Verma.",
                "language_pref": "auto",
            },
        },
        {
            "name": "3_autonomous_career_goal_end_to_end",
            "payload": {
                "message": (
                    "Autonomous Career Goal: compare my attached resume against this job role, add a P0 interview prep task, "
                    "schedule a 45 minute mock interview for kal subah 11 baje, generate a PDF prep report, and prepare an application "
                    "email to careers@novastack.example for confirmation."
                ),
                "language_pref": "en",
                "page_context": {
                    "url": "https://www.linkedin.com/jobs/view/9988776655/",
                    "title": "Senior AI & Python Engineer — NovaStack Labs",
                    "visibleText": "Role: Senior AI & Python Engineer at NovaStack Labs. Requirements: FastAPI, LLM tool calling, OAuth 2.0, Chrome MV3, SQLite FTS5. Contact: careers@novastack.example.",
                },
                "attached_document": {
                    "filename": "candidate_resume.txt",
                    "kind": "text",
                    "extracted_text": "Skills: Python 3.12, FastAPI, SSE Streaming, Chrome Extensions MV3, SQLite FTS5, Official Gmail OAuth 2.0.",
                },
            },
        },
        {
            "name": "4_navigator_hinglish_budget_search",
            "payload": {
                "message": "Amazon par 1500 ke andar best power bank search open karo.",
                "language_pref": "hinglish",
            },
        },
    ]

    results = []
    with TestClient(app) as client:
        for idx, sc in enumerate(scenarios):
            if idx > 1 and settings.has_groq_key():
                time.sleep(6)
            t0 = time.perf_counter()
            resp = client.post("/api/v1/chat/stream", json=sc["payload"], headers=headers)
            wall_ms = round((time.perf_counter() - t0) * 1000, 1)
            parsed = _parse_sse(resp.text)
            ok = resp.status_code == 200 and parsed["error"] is None and bool(parsed["done"])
            results.append(
                {
                    "scenario": sc["name"],
                    "http_status": resp.status_code,
                    "ok": ok,
                    "wall_ms": wall_ms,
                    "backend_elapsed_ms": parsed["done"].get("elapsed_ms"),
                    "model_used": parsed["done"].get("model_used"),
                    "tools_executed": [t["name"] for t in parsed["tools"]],
                    "cards_generated": parsed["cards"],
                    "manual_steps_saved": parsed["done"].get("manual_steps_saved"),
                    "response_chars": parsed["delta_chars"],
                    "error": parsed["error"],
                }
            )

    # Clean up benchmark task rows created during scenario 3
    with db.connect() as conn:
        conn.execute("DELETE FROM tasks WHERE user_id = 'local_default' AND created_at >= datetime('now', '-5 minutes')")

    print(json.dumps({"ai_configured": settings.has_groq_key(), "results": results}, indent=2))


if __name__ == "__main__":
    run_benchmark()
