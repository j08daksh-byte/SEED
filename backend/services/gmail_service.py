"""Official Gmail API OAuth 2.0 integration + safe Demo Mode fallback."""

from __future__ import annotations

import base64
import json
import re
import secrets
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from backend.config import Settings
from backend.db import Database
from backend.services.demo_data import DEMO_PROFILE_EMAIL, demo_mailbox
from backend.services.token_crypto import read_encrypted_token, write_encrypted_token

# Minimum scope supporting read, drafts, send, mark read/unread, archive, and labels
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


class GmailAuthError(Exception):
    """Raised when Gmail OAuth is missing, expired, or misconfigured."""


class GmailService:
    """Handles official Gmail API operations with explicit privacy consent & OAuth 2.0."""

    def __init__(self, settings: Settings, db: Database) -> None:
        self.settings = settings
        self.db = db

    def _client_config(self) -> Optional[dict[str, Any]]:
        if self.settings.gmail_credentials_path.exists():
            raw = json.loads(self.settings.gmail_credentials_path.read_text(encoding="utf-8"))
            if "installed" in raw or "web" in raw:
                return raw
        if self.settings.google_client_id and self.settings.google_client_secret:
            return {
                "web": {
                    "client_id": self.settings.google_client_id,
                    "client_secret": self.settings.google_client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.settings.google_redirect_uri],
                }
            }
        return None

    def _token_path_for_user(self, user_id: str = "local_default") -> Path:
        if user_id == "local_default":
            return self.settings.data_dir / "gmail_token.enc"
        safe_uid = re.sub(r"[^a-zA-Z0-9_-]", "_", user_id)[:64] or "user"
        return self.settings.data_dir / "tokens" / safe_uid / "gmail_token.enc"

    def _legacy_token_path(self, user_id: str = "local_default") -> Optional[Path]:
        if user_id == "local_default":
            return self.settings.gmail_token_path
        return None

    def _consent_keys(self, user_id: str = "local_default") -> tuple[str, str]:
        if user_id == "local_default":
            return "mailbox_ai_consent", "mailbox_ai_consent_email"
        return f"mailbox_ai_consent::{user_id}", f"mailbox_ai_consent_email::{user_id}"

    def _has_any_token_file(self, user_id: str = "local_default") -> bool:
        if self._token_path_for_user(user_id).exists():
            return True
        legacy = self._legacy_token_path(user_id)
        return bool(legacy and legacy.exists())

    def _load_credentials(self, user_id: str = "local_default") -> Optional[Credentials]:
        enc_path = self._token_path_for_user(user_id)
        legacy_path = self._legacy_token_path(user_id)
        raw_info: Optional[dict[str, Any]] = None

        if enc_path.exists():
            try:
                raw_info = json.loads(read_encrypted_token(enc_path, self.settings.session_secret))
            except Exception:
                return None
        elif legacy_path and legacy_path.exists():
            try:
                raw_info = json.loads(legacy_path.read_text(encoding="utf-8"))
            except Exception:
                return None
        else:
            return None

        try:
            creds = Credentials.from_authorized_user_info(raw_info, scopes=GMAIL_SCOPES)
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
                write_encrypted_token(enc_path, creds.to_json(), self.settings.session_secret)
            if creds and creds.valid:
                return creds
        except Exception:
            return None
        return None

    def is_demo_enabled(self) -> bool:
        if self.settings.is_production():
            return self.db.get_bool_setting("demo_mode", False)
        return self.db.get_bool_setting("demo_mode", self.settings.demo_mode_default)

    def has_mailbox_ai_consent(
        self, current_email: Optional[str] = None, user_id: str = "local_default"
    ) -> bool:
        c_key, e_key = self._consent_keys(user_id)
        if not self.db.get_bool_setting(c_key, False):
            return False
        if current_email:
            bound = self.db.get_setting(e_key)
            if bound and bound != current_email:
                return False
        return True

    def get_status(self, user_id: str = "local_default") -> dict[str, Any]:
        oauth_configured = self.settings.has_gmail_oauth_client()
        token_exists = self._has_any_token_file(user_id)
        creds = self._load_credentials(user_id=user_id)
        connected_email: Optional[str] = None
        token_error = False
        if creds:
            try:
                service = build("gmail", "v1", credentials=creds, cache_discovery=False)
                profile = service.users().getProfile(userId="me").execute()
                connected_email = profile.get("emailAddress")
            except Exception:
                connected_email = None
                token_error = True
        elif token_exists:
            token_error = True

        # Fail closed: never silently drop to demo mode when a broken/expired live token exists on disk
        demo_active = (not connected_email) and (not token_error) and self.is_demo_enabled()
        mode = "live" if connected_email else ("token_error" if token_error else ("demo" if demo_active else "disconnected"))
        return {
            "oauth_configured": oauth_configured,
            "connected": bool(connected_email),
            "token_error": token_error,
            "mode": mode,
            "email": connected_email or (DEMO_PROFILE_EMAIL if demo_active else None),
            "demo_mode": demo_active,
            "mailbox_ai_consent": self.has_mailbox_ai_consent(connected_email, user_id=user_id) if connected_email else False,
            "scopes": GMAIL_SCOPES,
            "setup_required": (
                "Stored Gmail OAuth token expired or was revoked. Disconnect or reconnect Gmail in Settings."
                if token_error
                else (
                    None
                    if oauth_configured
                    else "Add Google OAuth credentials (GOOGLE_CLIENT_ID & GOOGLE_CLIENT_SECRET in .env or backend/data/credentials.json). See docs/GOOGLE_CLOUD_SETUP.md."
                )
            ),
        }

    def start_oauth(self, user_id: str = "local_default") -> dict[str, Any]:
        client_config = self._client_config()
        if not client_config:
            raise GmailAuthError(
                "Google OAuth client credentials are not configured yet. "
                "Follow docs/GOOGLE_CLOUD_SETUP.md to add credentials.json or GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET."
            )
        state = secrets.token_urlsafe(24)
        flow = Flow.from_client_config(
            client_config,
            scopes=GMAIL_SCOPES,
            redirect_uri=self.settings.google_redirect_uri,
        )
        auth_url, _ = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
            state=state,
        )
        code_verifier = getattr(flow, "code_verifier", None)
        self.db.save_oauth_state(state=state, code_verifier=code_verifier, user_id=user_id)
        self.db.log_event("gmail_oauth_started", {"user_id": user_id, "redirect_uri": self.settings.google_redirect_uri})
        return {"auth_url": auth_url, "state": state}

    def handle_oauth_callback(self, code: str, state: str) -> dict[str, Any]:
        state_row = self.db.pop_oauth_state(state)
        if not state_row:
            raise GmailAuthError("Invalid or expired OAuth state parameter. Please restart Gmail connection.")
        user_id = str(state_row.get("user_id") or "local_default")
        client_config = self._client_config()
        if not client_config:
            raise GmailAuthError("Google OAuth client configuration missing.")
        flow = Flow.from_client_config(
            client_config,
            scopes=GMAIL_SCOPES,
            state=state,
            redirect_uri=self.settings.google_redirect_uri,
        )
        if state_row.get("code_verifier"):
            flow.code_verifier = state_row["code_verifier"]
        flow.fetch_token(code=code)
        creds = flow.credentials
        tok_path = self._token_path_for_user(user_id)
        write_encrypted_token(tok_path, creds.to_json(), self.settings.session_secret)

        service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        profile = service.users().getProfile(userId="me").execute()
        email_addr = profile.get("emailAddress", "connected")
        c_key, e_key = self._consent_keys(user_id)
        prev_email = self.db.get_setting(e_key)
        if prev_email != email_addr:
            self.db.set_setting(c_key, "false")
            self.db.set_setting(e_key, email_addr)
        self.db.log_event("gmail_oauth_connected", {"user_id": user_id, "email": email_addr})
        return {"connected": True, "email": email_addr, "user_id": user_id}

    def disconnect(self, user_id: str = "local_default") -> dict[str, Any]:
        tok_path = self._token_path_for_user(user_id)
        if tok_path.exists():
            tok_path.unlink()
        legacy = self._legacy_token_path(user_id)
        if legacy and legacy.exists():
            legacy.unlink()
        c_key, e_key = self._consent_keys(user_id)
        self.db.set_setting(c_key, "false")
        self.db.set_setting(e_key, "")
        self.db.log_event("gmail_disconnected", {"user_id": user_id})
        return {"connected": False}

    def _get_live_service(self, user_id: str = "local_default"):
        creds = self._load_credentials(user_id=user_id)
        if not creds:
            return None
        return build("gmail", "v1", credentials=creds, cache_discovery=False)

    def _require_live_or_demo(self, user_id: str = "local_default") -> tuple[Any, bool]:
        """Return (gmail_api_service, is_demo). Fails closed on broken live tokens."""
        live = self._get_live_service(user_id=user_id)
        if live is not None:
            return live, False
        if self._has_any_token_file(user_id):
            raise GmailAuthError(
                "Stored Gmail OAuth session expired or failed verification. Please disconnect or reconnect Gmail in Settings."
            )
        if self.is_demo_enabled():
            return None, True
        raise GmailAuthError(
            "Gmail is not connected and Demo Mode is disabled. Connect Gmail OAuth in Settings or enable Demo Mode."
        )

    @staticmethod
    def _decode_body(payload: dict[str, Any]) -> str:
        if payload.get("body", {}).get("data"):
            raw = payload["body"]["data"]
            return base64.urlsafe_b64decode(raw.encode("utf-8")).decode("utf-8", errors="replace")
        for part in payload.get("parts") or []:
            mime = part.get("mimeType", "")
            if mime == "text/plain" and part.get("body", {}).get("data"):
                raw = part["body"]["data"]
                return base64.urlsafe_b64decode(raw.encode("utf-8")).decode("utf-8", errors="replace")
        for part in payload.get("parts") or []:
            nested = GmailService._decode_body(part)
            if nested:
                return nested
        return ""

    @staticmethod
    def _headers_map(headers: list[dict[str, str]]) -> dict[str, str]:
        return {h["name"].lower(): h["value"] for h in headers if "name" in h and "value" in h}

    def search_messages(self, query: str = "", max_results: int = 8, user_id: str = "local_default") -> dict[str, Any]:
        live, is_demo = self._require_live_or_demo(user_id=user_id)
        if is_demo:
            items = demo_mailbox.search(query=query, max_results=max_results)
            return {"mode": "demo", "is_demo": True, "query": query, "results": items}

        try:
            resp = (
                live.users()
                .messages()
                .list(userId="me", q=query or "in:inbox", maxResults=min(max_results, 15))
                .execute()
            )
            messages_meta = resp.get("messages") or []
            results = []
            for m in messages_meta:
                full = (
                    live.users()
                    .messages()
                    .get(
                        userId="me",
                        id=m["id"],
                        format="metadata",
                        metadataHeaders=["From", "To", "Subject", "Date"],
                    )
                    .execute()
                )
                h = self._headers_map(full.get("payload", {}).get("headers", []))
                labels = full.get("labelIds") or []
                results.append(
                    {
                        "messageId": full["id"],
                        "threadId": full.get("threadId"),
                        "subject": h.get("subject", "(No subject)"),
                        "from": h.get("from", ""),
                        "date": h.get("date", ""),
                        "snippet": full.get("snippet", ""),
                        "labels": labels,
                        "unread": "UNREAD" in labels,
                        "is_demo": False,
                    }
                )
            return {"mode": "live", "is_demo": False, "query": query, "results": results}
        except HttpError as exc:
            raise GmailAuthError(f"Gmail API search failed: {exc}") from exc

    def read_thread(self, thread_id: str, user_id: str = "local_default") -> dict[str, Any]:
        live, is_demo = self._require_live_or_demo(user_id=user_id)
        if is_demo:
            data = demo_mailbox.read_thread(thread_id)
            return {"mode": "demo", "is_demo": True, "thread": data}

        try:
            thread = live.users().threads().get(userId="me", id=thread_id, format="full").execute()
            parsed_msgs = []
            subject = "(No subject)"
            for idx, msg in enumerate(thread.get("messages") or []):
                h = self._headers_map(msg.get("payload", {}).get("headers", []))
                if idx == 0 and h.get("subject"):
                    subject = h["subject"]
                body_text = self._decode_body(msg.get("payload", {}))[:4500]
                parsed_msgs.append(
                    {
                        "id": msg["id"],
                        "messageIdHeader": h.get("message-id", ""),
                        "referencesHeader": h.get("references", ""),
                        "from": h.get("from", ""),
                        "to": h.get("to", ""),
                        "date": h.get("date", ""),
                        "subject": h.get("subject", subject),
                        "body": body_text or msg.get("snippet", ""),
                    }
                )
            return {
                "mode": "live",
                "is_demo": False,
                "thread": {
                    "threadId": thread["id"],
                    "subject": subject,
                    "messages": parsed_msgs,
                },
            }
        except HttpError as exc:
            raise GmailAuthError(f"Gmail API read thread failed: {exc}") from exc

    def _build_raw_mime(
        self,
        to: str,
        subject: str,
        body: str,
        in_reply_to: Optional[str] = None,
        references: Optional[str] = None,
    ) -> str:
        msg = EmailMessage()
        msg["To"] = to
        msg["Subject"] = subject
        if in_reply_to:
            msg["In-Reply-To"] = in_reply_to
            msg["References"] = references or in_reply_to
        msg.set_content(body)
        return base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")

    def create_draft(
        self, to: str, subject: str, body: str, thread_id: Optional[str] = None, user_id: str = "local_default"
    ) -> dict[str, Any]:
        live, is_demo = self._require_live_or_demo(user_id=user_id)
        if is_demo:
            draft = demo_mailbox.create_draft(to=to, subject=subject, body=body, thread_id=thread_id)
            return {"mode": "demo", "is_demo": True, "draft": draft}

        try:
            raw = self._build_raw_mime(to=to, subject=subject, body=body)
            message_obj: dict[str, Any] = {"raw": raw}
            if thread_id:
                message_obj["threadId"] = thread_id
            created = live.users().drafts().create(userId="me", body={"message": message_obj}).execute()
            return {
                "mode": "live",
                "is_demo": False,
                "draft": {
                    "draftId": created["id"],
                    "messageId": created.get("message", {}).get("id"),
                    "threadId": created.get("message", {}).get("threadId"),
                    "to": to,
                    "subject": subject,
                    "body": body,
                    "is_demo": False,
                },
            }
        except HttpError as exc:
            raise GmailAuthError(f"Failed to create Gmail draft: {exc}") from exc

    def update_draft(self, draft_id: str, to: str, subject: str, body: str, user_id: str = "local_default") -> dict[str, Any]:
        live, is_demo = self._require_live_or_demo(user_id=user_id)
        if is_demo:
            draft = demo_mailbox.update_draft(draft_id=draft_id, to=to, subject=subject, body=body)
            return {"mode": "demo", "is_demo": True, "draft": draft}

        try:
            raw = self._build_raw_mime(to=to, subject=subject, body=body)
            updated = (
                live.users()
                .drafts()
                .update(userId="me", id=draft_id, body={"message": {"raw": raw}})
                .execute()
            )
            return {
                "mode": "live",
                "is_demo": False,
                "draft": {
                    "draftId": updated["id"],
                    "messageId": updated.get("message", {}).get("id"),
                    "to": to,
                    "subject": subject,
                    "body": body,
                    "is_demo": False,
                },
            }
        except HttpError as exc:
            raise GmailAuthError(f"Failed to update Gmail draft: {exc}") from exc

    def list_drafts(self, max_results: int = 10, user_id: str = "local_default") -> dict[str, Any]:
        live, is_demo = self._require_live_or_demo(user_id=user_id)
        if is_demo:
            return {"mode": "demo", "is_demo": True, "drafts": demo_mailbox.list_drafts()[:max_results]}
        try:
            resp = live.users().drafts().list(userId="me", maxResults=min(max_results, 15)).execute()
            drafts = []
            for d in resp.get("drafts") or []:
                full = live.users().drafts().get(userId="me", id=d["id"], format="metadata").execute()
                msg = full.get("message", {})
                h = self._headers_map(msg.get("payload", {}).get("headers", []))
                drafts.append(
                    {
                        "draftId": d["id"],
                        "messageId": msg.get("id"),
                        "threadId": msg.get("threadId"),
                        "to": h.get("to", ""),
                        "subject": h.get("subject", "(No subject)"),
                        "snippet": msg.get("snippet", ""),
                        "is_demo": False,
                    }
                )
            return {"mode": "live", "is_demo": False, "drafts": drafts}
        except HttpError as exc:
            raise GmailAuthError(f"Failed to list Gmail drafts: {exc}") from exc

    def delete_draft(self, draft_id: str, user_id: str = "local_default") -> dict[str, Any]:
        live, is_demo = self._require_live_or_demo(user_id=user_id)
        if is_demo:
            ok = demo_mailbox.delete_draft(draft_id)
            return {"mode": "demo", "is_demo": True, "deleted": ok, "draftId": draft_id}
        try:
            live.users().drafts().delete(userId="me", id=draft_id).execute()
            return {"mode": "live", "is_demo": False, "deleted": True, "draftId": draft_id}
        except HttpError as exc:
            raise GmailAuthError(f"Failed to delete Gmail draft: {exc}") from exc

    def send_message(
        self,
        to: str,
        subject: str,
        body: str,
        thread_id: Optional[str] = None,
        in_reply_to: Optional[str] = None,
        references: Optional[str] = None,
        user_id: str = "local_default",
    ) -> dict[str, Any]:
        """Only invoked by the explicit user-confirmed action endpoint."""
        live, is_demo = self._require_live_or_demo(user_id=user_id)
        if is_demo:
            sent = demo_mailbox.send_message(to=to, subject=subject, body=body, thread_id=thread_id)
            return {"mode": "demo", "is_demo": True, "verified": True, "sent": sent}

        try:
            final_subject = subject
            reply_msg_id = in_reply_to
            reply_refs = references
            if thread_id and (not reply_msg_id or not final_subject.lower().startswith("re:")):
                thread_meta = live.users().threads().get(
                    userId="me",
                    id=thread_id,
                    format="metadata",
                    metadataHeaders=["Message-ID", "References", "Subject"],
                ).execute()
                msgs = thread_meta.get("messages") or []
                if msgs:
                    last_h = self._headers_map(msgs[-1].get("payload", {}).get("headers", []))
                    if not reply_msg_id:
                        reply_msg_id = last_h.get("message-id")
                    if not reply_refs:
                        prev_refs = last_h.get("references", "")
                        reply_refs = f"{prev_refs} {reply_msg_id}".strip() if reply_msg_id else prev_refs
                    if not final_subject.lower().startswith("re:"):
                        orig_sub = last_h.get("subject") or final_subject
                        final_subject = orig_sub if orig_sub.lower().startswith("re:") else f"Re: {orig_sub}"

            raw = self._build_raw_mime(
                to=to,
                subject=final_subject,
                body=body,
                in_reply_to=reply_msg_id,
                references=reply_refs,
            )
            payload: dict[str, Any] = {"raw": raw}
            if thread_id:
                payload["threadId"] = thread_id
            sent = live.users().messages().send(userId="me", body=payload).execute()
            return {
                "mode": "live",
                "is_demo": False,
                "verified": bool(sent.get("id")),
                "sent": {
                    "id": sent.get("id"),
                    "threadId": sent.get("threadId"),
                    "labelIds": sent.get("labelIds", []),
                    "to": to,
                    "subject": final_subject,
                },
            }
        except HttpError as exc:
            raise GmailAuthError(f"Gmail API send failed: {exc}") from exc

    def modify_labels(
        self,
        message_or_thread_id: str,
        add_labels: Optional[list[str]] = None,
        remove_labels: Optional[list[str]] = None,
        user_id: str = "local_default",
    ) -> dict[str, Any]:
        live, is_demo = self._require_live_or_demo(user_id=user_id)
        if is_demo:
            res = demo_mailbox.modify_labels(
                thread_or_msg_id=message_or_thread_id,
                add_labels=add_labels,
                remove_labels=remove_labels,
            )
            return {"mode": "demo", "is_demo": True, "modified": res}

        body = {
            "addLabelIds": add_labels or [],
            "removeLabelIds": remove_labels or [],
        }
        try:
            # Try thread modify first if id looks like thread or message; messages().modify works on messageId
            try:
                res = (
                    live.users()
                    .messages()
                    .modify(userId="me", id=message_or_thread_id, body=body)
                    .execute()
                )
            except HttpError:
                res = (
                    live.users()
                    .threads()
                    .modify(userId="me", id=message_or_thread_id, body=body)
                    .execute()
                )
            return {"mode": "live", "is_demo": False, "modified": res}
        except HttpError as exc:
            raise GmailAuthError(f"Failed to modify Gmail labels: {exc}") from exc
