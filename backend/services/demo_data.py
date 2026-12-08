"""Clearly labeled sample-data demonstration mode for offline/pre-OAuth fallback."""

from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone
from typing import Any

DEMO_PROFILE_EMAIL = "demo.alex@example-milo-sandbox.test"

_INITIAL_DEMO_THREADS: list[dict[str, Any]] = [
    {
        "threadId": "demo_thread_001",
        "subject": "Interview Invitation: Frontend / AI Engineering Intern at NovaStack",
        "snippet": "Hi Alex, we loved your Chrome extension project. Please confirm your 30-min technical round slot before Friday 5:00 PM IST.",
        "labels": ["INBOX", "UNREAD", "IMPORTANT"],
        "unread": True,
        "date": "2026-12-08T10:30:00+05:30",
        "from": "Ananya Verma <ananya.verma@novastack-demo.test>",
        "to": DEMO_PROFILE_EMAIL,
        "messages": [
            {
                "id": "demo_msg_001a",
                "from": "Ananya Verma <ananya.verma@novastack-demo.test>",
                "to": DEMO_PROFILE_EMAIL,
                "date": "2026-12-08T10:30:00+05:30",
                "subject": "Interview Invitation: Frontend / AI Engineering Intern at NovaStack",
                "body": (
                    "Hi Alex,\n\n"
                    "We reviewed your GitHub portfolio and Chrome extension work and would love to invite you "
                    "for a 30-minute technical round with our engineering lead.\n\n"
                    "Action required: Please reply with your preferred slot (Thursday 4 PM IST or Friday 11 AM IST) "
                    "and attach your updated resume link before Friday, Dec 11 at 5:00 PM IST.\n\n"
                    "Best regards,\nAnanya Verma\nTalent Team, NovaStack"
                ),
            }
        ],
    },
    {
        "threadId": "demo_thread_002",
        "subject": "Hackathon Final Demo Slot & Submission Checklist (Deadline: Dec 10)",
        "snippet": "Reminder: Upload your GitHub repo link and 2-minute live demo script by Dec 10, 11:59 PM IST.",
        "labels": ["INBOX", "UNREAD", "IMPORTANT"],
        "unread": True,
        "date": "2026-12-08T16:15:00+05:30",
        "from": "BuildSprint Organizers <team@buildsprint-demo.test>",
        "to": DEMO_PROFILE_EMAIL,
        "messages": [
            {
                "id": "demo_msg_002a",
                "from": "BuildSprint Organizers <team@buildsprint-demo.test>",
                "to": DEMO_PROFILE_EMAIL,
                "date": "2026-12-08T16:15:00+05:30",
                "subject": "Hackathon Final Demo Slot & Submission Checklist (Deadline: Dec 10)",
                "body": (
                    "Hey Builders!\n\n"
                    "Final judging is right around the corner. Please ensure these 3 items are submitted by Dec 10, 11:59 PM IST:\n"
                    "1. Public GitHub repository with clear README and .env.example (no secrets).\n"
                    "2. Live working demo (3 minutes max + 2 minutes Q&A).\n"
                    "3. Architecture slide or diagram.\n\n"
                    "Good luck!\nBuildSprint Team"
                ),
            }
        ],
    },
    {
        "threadId": "demo_thread_003",
        "subject": "Re: Quick question about FastAPI SSE streaming",
        "snippet": "Thanks! Switching to httpx AsyncClient fixed the chunk buffering issue.",
        "labels": ["INBOX"],
        "unread": False,
        "date": "2026-12-07T19:45:00+05:30",
        "from": "Rohan Kulkarni <rohan@devpeer-demo.test>",
        "to": DEMO_PROFILE_EMAIL,
        "messages": [
            {
                "id": "demo_msg_003a",
                "from": DEMO_PROFILE_EMAIL,
                "to": "Rohan Kulkarni <rohan@devpeer-demo.test>",
                "date": "2026-12-07T18:10:00+05:30",
                "subject": "Quick question about FastAPI SSE streaming",
                "body": "Hey Rohan, did StreamingResponse flush immediately for you with uvicorn?",
            },
            {
                "id": "demo_msg_003b",
                "from": "Rohan Kulkarni <rohan@devpeer-demo.test>",
                "to": DEMO_PROFILE_EMAIL,
                "date": "2026-12-07T19:45:00+05:30",
                "subject": "Re: Quick question about FastAPI SSE streaming",
                "body": "Thanks! Switching to httpx AsyncClient + X-Accel-Buffering: no fixed the chunk buffering issue.",
            },
        ],
    },
]


class DemoMailboxStore:
    """In-memory clearly labeled sandbox mailbox used only when Demo Mode is active."""

    def __init__(self) -> None:
        self.threads: list[dict[str, Any]] = copy.deepcopy(_INITIAL_DEMO_THREADS)
        self.drafts: dict[str, dict[str, Any]] = {}
        self.sent_messages: list[dict[str, Any]] = []

    def search(self, query: str = "", max_results: int = 10) -> list[dict[str, Any]]:
        q = (query or "").lower().strip()
        tokens = [t for t in q.replace("is:", "").replace("in:", "").split() if t]
        matches = []
        for t in self.threads:
            haystack = " ".join(
                [
                    t["subject"],
                    t["snippet"],
                    t["from"],
                    " ".join(t["labels"]),
                    " ".join(m["body"] for m in t["messages"]),
                ]
            ).lower()
            if not tokens or any(tok in haystack for tok in tokens) or q in ("", "inbox", "all", "important"):
                if "unread" in tokens and not t["unread"]:
                    continue
                if "important" in tokens and "IMPORTANT" not in t["labels"]:
                    continue
                matches.append(
                    {
                        "threadId": t["threadId"],
                        "messageId": t["messages"][-1]["id"],
                        "subject": t["subject"],
                        "from": t["from"],
                        "date": t["date"],
                        "snippet": t["snippet"],
                        "labels": t["labels"],
                        "unread": t["unread"],
                        "is_demo": True,
                    }
                )
        return matches[:max_results]

    def read_thread(self, thread_id: str) -> dict[str, Any]:
        for t in self.threads:
            if t["threadId"] == thread_id:
                return {**copy.deepcopy(t), "is_demo": True}
        raise ValueError(f"Demo thread '{thread_id}' not found")

    def create_draft(self, to: str, subject: str, body: str, thread_id: str | None = None) -> dict[str, Any]:
        draft_id = f"demo_draft_{uuid.uuid4().hex[:8]}"
        draft = {
            "draftId": draft_id,
            "to": to,
            "subject": subject,
            "body": body,
            "threadId": thread_id,
            "updatedAt": datetime.now(timezone.utc).isoformat(),
            "is_demo": True,
        }
        self.drafts[draft_id] = draft
        return draft

    def update_draft(self, draft_id: str, to: str, subject: str, body: str) -> dict[str, Any]:
        draft = self.drafts.get(draft_id) or {"draftId": draft_id, "threadId": None}
        draft.update(
            {
                "to": to,
                "subject": subject,
                "body": body,
                "updatedAt": datetime.now(timezone.utc).isoformat(),
                "is_demo": True,
            }
        )
        self.drafts[draft_id] = draft
        return draft

    def list_drafts(self) -> list[dict[str, Any]]:
        return [copy.deepcopy(d) for d in self.drafts.values()]

    def delete_draft(self, draft_id: str) -> bool:
        return self.drafts.pop(draft_id, None) is not None

    def send_message(self, to: str, subject: str, body: str, thread_id: str | None = None) -> dict[str, Any]:
        msg_id = f"demo_sent_{uuid.uuid4().hex[:8]}"
        now_iso = datetime.now(timezone.utc).isoformat()
        target_thread_id = thread_id or f"demo_thread_{uuid.uuid4().hex[:6]}"
        final_subject = subject
        if thread_id:
            for t in self.threads:
                if t["threadId"] == thread_id:
                    if not final_subject.lower().startswith("re:"):
                        final_subject = f"Re: {final_subject}"
                    t["messages"].append(
                        {
                            "id": msg_id,
                            "from": DEMO_PROFILE_EMAIL,
                            "to": to,
                            "date": now_iso,
                            "subject": final_subject,
                            "body": body,
                        }
                    )
                    t["snippet"] = body[:120]
                    break
        record = {
            "id": msg_id,
            "threadId": target_thread_id,
            "to": to,
            "subject": final_subject,
            "body": body,
            "sentAt": now_iso,
            "is_demo": True,
            "note": "SIMULATED IN DEMO MODE — no real email left your device.",
        }
        self.sent_messages.append(record)
        return record

    def modify_labels(
        self,
        thread_or_msg_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        add_set = set(add_labels or [])
        rem_set = set(remove_labels or [])
        for t in self.threads:
            if t["threadId"] == thread_or_msg_id or any(m["id"] == thread_or_msg_id for m in t["messages"]):
                labels = set(t["labels"])
                labels.update(add_set)
                labels.difference_update(rem_set)
                t["labels"] = sorted(labels)
                t["unread"] = "UNREAD" in labels
                return {
                    "id": thread_or_msg_id,
                    "threadId": t["threadId"],
                    "labels": t["labels"],
                    "unread": t["unread"],
                    "is_demo": True,
                }
        raise ValueError(f"Demo message/thread '{thread_or_msg_id}' not found")


demo_mailbox = DemoMailboxStore()
