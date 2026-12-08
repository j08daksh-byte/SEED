"""MILO Hackathon Edition — Local FastAPI Backend on 127.0.0.1:8788."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from email.utils import parseaddr

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

from backend.ai.registry import get_ai_provider
from backend.config import settings
from backend.db import Database
from backend.services.capability_registry import get_capability_catalog
from backend.services.document_service import EXPORTS_DIR, extract_uploaded_document
from backend.services.gmail_service import GmailAuthError, GmailService
from backend.services.navigator_service import build_grounded_comparison, parse_navigation_intent
from backend.services.orchestrator import ChatOrchestrator
from backend.services.planner_service import build_daily_execution_plan, complete_task

db = Database(settings.db_path)
ai_provider = get_ai_provider(settings)
gmail_service = GmailService(settings, db)
orchestrator = ChatOrchestrator(settings, db, ai_provider, gmail_service)

app = FastAPI(
    title="MILO Hackathon Edition Backend",
    version="1.0.0",
    description="Local-first FastAPI backend for MILO Chrome MV3 Side Panel Companion.",
)


def _is_allowed_origin(origin: Optional[str]) -> bool:
    if not origin:
        return True
    if origin in ("http://127.0.0.1:8788", "http://localhost:8788"):
        return True
    if origin.startswith("chrome-extension://"):
        if not settings.allowed_extension_ids:
            return True
        ext_id = origin.replace("chrome-extension://", "").split("/")[0]
        return ext_id in settings.allowed_extension_ids
    return False


app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^(chrome-extension://[a-z]{32}|http://(127\.0\.0\.1|localhost):8788)$",
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-MILO-Token"],
)


def require_auth(
    request: Request,
    x_milo_token: Optional[str] = Header(default=None, alias="X-MILO-Token"),
) -> None:
    origin = request.headers.get("origin")
    if origin and not _is_allowed_origin(origin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin not allowed by MILO local backend policy.",
        )
    if not x_milo_token or not secrets.compare_digest(x_milo_token, settings.api_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid X-MILO-Token. Pair the extension in Settings.",
        )


# --- Request Models ---
class PairRequest(BaseModel):
    manual_token: Optional[str] = None


class PreferencesUpdate(BaseModel):
    mailbox_ai_consent: Optional[bool] = None
    demo_mode: Optional[bool] = None
    preferred_language: Optional[str] = None
    active_model: Optional[str] = None
    groq_api_key: Optional[str] = None


class CreateConversationRequest(BaseModel):
    title: str = "New Chat"
    language_pref: str = "auto"


class ChatStreamRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=12000)
    language_pref: str = "auto"
    page_context: Optional[dict[str, Any]] = None
    attached_document: Optional[dict[str, Any]] = None
    screenshot_attached: bool = False
    model_override: Optional[str] = None


class DocumentExtractRequest(BaseModel):
    filename: str
    content_base64: str


class ConfirmActionRequest(BaseModel):
    to: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    save_as_draft_only: bool = False


class NavigatorParseRequest(BaseModel):
    query: str
    site: Optional[str] = None
    max_budget: Optional[int] = None


class NavigatorCompareRequest(BaseModel):
    items: list[dict[str, Any]]
    max_budget: Optional[int] = None
    source_url: str = ""


# --- Public / Pairing / Health Routes ---
@app.get("/health")
def health() -> dict[str, Any]:
    caps = ai_provider.capabilities()
    return {
        "status": "ok",
        "service": "milo-hackathon-backend",
        "port": settings.port,
        "ai_configured": caps.configured,
        "provider": caps.provider_name,
        "default_model": caps.default_model,
        "supports_vision": caps.supports_vision,
        "auth_required": True,
    }


@app.get("/api/v1/auth/pairing-info")
def pairing_info() -> dict[str, Any]:
    return {
        "pairing_required": True,
        "allowed_extension_ids_configured": bool(settings.allowed_extension_ids),
        "token_file_hint": "backend/data/.milo_token",
    }


@app.post("/api/v1/auth/pair")
def pair_extension(request: Request, body: PairRequest) -> dict[str, Any]:
    """
    Pair ONLY when caller presents the local backend token OR originates from an
    explicitly allowlisted chrome-extension://<id> in MILO_ALLOWED_EXTENSION_IDS.
    """
    origin = request.headers.get("origin") or ""
    if body.manual_token:
        if not secrets.compare_digest(body.manual_token.strip(), settings.api_token):
            raise HTTPException(status_code=401, detail="Provided local token did not match.")
        if origin.startswith("chrome-extension://"):
            ext_id = origin.replace("chrome-extension://", "").split("/")[0]
            db.log_event("extension_paired_manual", {"extension_id": ext_id})
        return {"paired": True, "api_token": settings.api_token}

    if origin.startswith("chrome-extension://") and settings.allowed_extension_ids:
        ext_id = origin.replace("chrome-extension://", "").split("/")[0]
        if ext_id in settings.allowed_extension_ids:
            db.log_event("extension_paired_allowlist", {"extension_id": ext_id})
            return {"paired": True, "api_token": settings.api_token}

    raise HTTPException(
        status_code=403,
        detail=(
            "Pairing requires the local token shown by start_milo.bat (backend/data/.milo_token) "
            "or an explicitly allowlisted Extension ID in MILO_ALLOWED_EXTENSION_IDS."
        ),
    )


# --- Authenticated Config & Status ---
@app.get("/api/v1/config/status", dependencies=[Depends(require_auth)])
async def config_status() -> dict[str, Any]:
    caps = ai_provider.capabilities()
    gmail_status = gmail_service.get_status()
    return {
        "ai": {
            "provider": caps.provider_name,
            "configured": caps.configured,
            "default_model": db.get_setting("active_model") or caps.default_model,
            "fallback_model": caps.fallback_model,
            "supports_streaming": caps.supports_streaming,
            "supports_tool_calling": caps.supports_tool_calling,
            "supports_vision": caps.supports_vision,
            "vision_model": caps.vision_model,
            "status_note": caps.status_note,
        },
        "gmail": gmail_status,
        "preferences": {
            "mailbox_ai_consent": db.get_bool_setting("mailbox_ai_consent", False),
            "demo_mode": db.get_bool_setting("demo_mode", settings.demo_mode_default),
            "preferred_language": db.get_setting("preferred_language", "auto"),
            "active_model": db.get_setting("active_model") or settings.default_model,
        },
    }


@app.post("/api/v1/config/preferences", dependencies=[Depends(require_auth)])
def update_preferences(body: PreferencesUpdate) -> dict[str, Any]:
    if body.mailbox_ai_consent is not None:
        gmail_stat = gmail_service.get_status()
        db.set_setting("mailbox_ai_consent", "true" if body.mailbox_ai_consent else "false")
        if body.mailbox_ai_consent and gmail_stat.get("email"):
            db.set_setting("mailbox_ai_consent_email", str(gmail_stat["email"]))
        db.log_event(
            "mailbox_ai_consent_updated",
            {"consent": body.mailbox_ai_consent, "email": gmail_stat.get("email")},
        )
    if body.demo_mode is not None:
        db.set_setting("demo_mode", "true" if body.demo_mode else "false")
    if body.preferred_language is not None and body.preferred_language in ("auto", "en", "hi", "hinglish"):
        db.set_setting("preferred_language", body.preferred_language)
    if body.active_model is not None and body.active_model.strip():
        db.set_setting("active_model", body.active_model.strip())
    if body.groq_api_key is not None and body.groq_api_key.strip():
        settings.set_runtime_groq_key(body.groq_api_key, persist_env=True)
        db.log_event("groq_key_updated", {"configured": True})
    return {"updated": True}


@app.get("/api/v1/ai/models", dependencies=[Depends(require_auth)])
async def list_ai_models() -> dict[str, Any]:
    try:
        models = await ai_provider.list_models()
        return {"ok": True, "models": models}
    except Exception as exc:
        return {"ok": False, "models": [], "error": str(exc)}


# --- Conversations ---
@app.get("/api/v1/conversations", dependencies=[Depends(require_auth)])
def list_conversations() -> dict[str, Any]:
    return {"conversations": db.list_conversations(limit=30)}


@app.post("/api/v1/conversations", dependencies=[Depends(require_auth)])
def create_conversation(body: CreateConversationRequest) -> dict[str, Any]:
    return {"conversation": db.create_conversation(title=body.title, language_pref=body.language_pref)}


@app.get("/api/v1/conversations/{conversation_id}", dependencies=[Depends(require_auth)])
def get_conversation(conversation_id: str) -> dict[str, Any]:
    conv = db.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"conversation": conv, "messages": db.get_messages(conversation_id, limit=60)}


@app.delete("/api/v1/conversations/{conversation_id}", dependencies=[Depends(require_auth)])
def delete_conversation(conversation_id: str) -> dict[str, Any]:
    deleted = db.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True}


# --- Streaming Chat & Tool Orchestration ---
@app.post("/api/v1/chat/stream", dependencies=[Depends(require_auth)])
async def chat_stream(body: ChatStreamRequest) -> StreamingResponse:
    generator = orchestrator.stream_turn(
        conversation_id=body.conversation_id,
        user_message=body.message,
        language_pref=body.language_pref,
        page_context=body.page_context,
        attached_document=body.attached_document,
        screenshot_attached=body.screenshot_attached,
        model_override=body.model_override,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# --- Pending Action Confirmation (Prevents Duplicate Sends) ---
@app.post("/api/v1/actions/{action_id}/confirm", dependencies=[Depends(require_auth)])
def confirm_action(action_id: str, body: ConfirmActionRequest) -> dict[str, Any]:
    existing = db.get_pending_action(action_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Action not found")
    if existing["status"] == "completed":
        return {
            "already_executed": True,
            "status": "completed",
            "result": existing["result"],
            "note": "Duplicate execution prevented by idempotency guard.",
        }
    if existing["status"] != "pending":
        raise HTTPException(status_code=409, detail=f"Action cannot be confirmed in status '{existing['status']}'")

    # Expiry check
    expires_at = existing.get("expires_at")
    if expires_at:
        try:
            exp_dt = datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
            if datetime.now(timezone.utc) > exp_dt:
                db.complete_pending_action(action_id, "expired", {"error": "Pending action expired"})
                raise HTTPException(status_code=409, detail="Pending action expired. Please generate a fresh confirmation card.")
        except ValueError:
            pass

    # Revalidate original account, live/demo mode, and authorization before claiming (fail closed!)
    payload_preview = dict(existing["payload"])
    current_gmail = gmail_service.get_status()
    bound_mode = payload_preview.get("mode")
    bound_email = payload_preview.get("account_email")
    current_mode = current_gmail.get("mode")
    current_email = current_gmail.get("email")

    if action_type := existing.get("action_type"):
        if action_type.startswith("gmail_") and (not bound_mode or not bound_email):
            raise HTTPException(
                status_code=409,
                detail="Fail-closed: pending Gmail action lacks verified account/mode binding.",
            )

    if current_mode in ("disconnected", "token_error"):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot execute action while mailbox state is '{current_mode}'.",
        )
    if bound_mode and current_mode != bound_mode:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Mode mismatch: action was prepared in '{bound_mode}' mode "
                f"but mailbox is currently in '{current_mode}' mode. Re-create the action safely."
            ),
        )
    if bound_email and current_email != bound_email:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Account mismatch: action was prepared for '{bound_email}' "
                f"but active mailbox is '{current_email}'. Re-create the action safely."
            ),
        )
    if current_mode == "live" and not current_gmail.get("mailbox_ai_consent"):
        raise HTTPException(
            status_code=403,
            detail="Mailbox authorization/consent is not active for this live account.",
        )

    # Validate final edited email fields BEFORE claiming execution slot
    if existing.get("action_type") == "gmail_send":
        cand_to = (body.to if body.to is not None else payload_preview.get("to", "")).strip()
        cand_sub = (body.subject if body.subject is not None else payload_preview.get("subject", "")).strip()
        cand_body = (body.body if body.body is not None else payload_preview.get("body", "")).strip()
        if not cand_to or not cand_sub or not cand_body:
            raise HTTPException(status_code=400, detail="Recipient, subject, and body are required.")
        if "\r" in cand_to or "\n" in cand_to or "\r" in cand_sub or "\n" in cand_sub:
            raise HTTPException(status_code=400, detail="Invalid line breaks in recipient or subject header.")
        _, parsed_addr = parseaddr(cand_to)
        if not parsed_addr or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", parsed_addr):
            raise HTTPException(status_code=400, detail="Invalid recipient email address.")
        if len(cand_sub) > 300 or len(cand_body) > 20000:
            raise HTTPException(status_code=400, detail="Subject or message body exceeds allowed size limit.")

    claimed = db.claim_pending_action_for_execution(action_id)
    if not claimed:
        raise HTTPException(status_code=409, detail="Action is already executing or completed.")

    payload = dict(claimed["payload"])
    action_type = claimed["action_type"]

    try:
        if action_type == "gmail_send":
            final_to = (body.to if body.to is not None else payload.get("to", "")).strip()
            final_subject = (body.subject if body.subject is not None else payload.get("subject", "")).strip()
            final_body = (body.body if body.body is not None else payload.get("body", "")).strip()

            updated_payload = {
                **payload,
                "to": final_to,
                "subject": final_subject,
                "body": final_body,
            }
            executed_payload_hash = hashlib.sha256(
                json.dumps(
                    {
                        "idempotency_key": claimed["idempotency_key"],
                        "mode": bound_mode,
                        "account_email": bound_email,
                        "to": final_to,
                        "subject": final_subject,
                        "body": final_body,
                        "thread_id": payload.get("thread_id"),
                    },
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()

            if body.save_as_draft_only:
                if payload.get("draft_id"):
                    res = gmail_service.update_draft(
                        draft_id=payload["draft_id"],
                        to=final_to,
                        subject=final_subject,
                        body=final_body,
                    )
                else:
                    res = gmail_service.create_draft(
                        to=final_to,
                        subject=final_subject,
                        body=final_body,
                        thread_id=payload.get("thread_id"),
                    )
                db.complete_pending_action(action_id, "pending", res, updated_payload=updated_payload)
                return {"status": "draft_saved", "action_id": action_id, "result": res}

            res = gmail_service.send_message(
                to=final_to,
                subject=final_subject,
                body=final_body,
                thread_id=payload.get("thread_id"),
                in_reply_to=payload.get("in_reply_to"),
            )
            sent_obj = res.get("sent") or {}
            receipt_hash = hashlib.sha256(
                json.dumps(
                    {
                        "action_id": action_id,
                        "idempotency_key": claimed["idempotency_key"],
                        "mode": bound_mode,
                        "account_email": bound_email,
                        "executed_payload_sha256": executed_payload_hash,
                        "sent_id": sent_obj.get("id"),
                        "sent_thread_id": sent_obj.get("threadId"),
                    },
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()
            res["executed_payload_sha256"] = executed_payload_hash
            res["receipt_sha256"] = receipt_hash
            db.complete_pending_action(action_id, "completed", res, updated_payload=updated_payload)
            db.log_event(
                "gmail_send_confirmed",
                {
                    "action_id": action_id,
                    "mode": res.get("mode"),
                    "account_email": bound_email,
                    "verified": res.get("verified"),
                    "executed_payload_sha256": executed_payload_hash,
                    "receipt_sha256": receipt_hash,
                },
            )
            return {
                "status": "completed",
                "action_id": action_id,
                "executed_payload_sha256": executed_payload_hash,
                "receipt_sha256": receipt_hash,
                "result": res,
            }

        if action_type == "gmail_modify_labels":
            res = gmail_service.modify_labels(
                message_or_thread_id=payload["message_or_thread_id"],
                add_labels=payload.get("add_labels"),
                remove_labels=payload.get("remove_labels"),
            )
            db.complete_pending_action(action_id, "completed", res)
            db.log_event("gmail_labels_confirmed", {"action_id": action_id, "mode": res.get("mode")})
            return {"status": "completed", "action_id": action_id, "result": res}

        db.complete_pending_action(action_id, "failed", {"error": f"Unknown action type: {action_type}"})
        raise HTTPException(status_code=400, detail=f"Unsupported action type: {action_type}")
    except GmailAuthError as exc:
        db.complete_pending_action(action_id, "failed", {"error": str(exc)})
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/actions/{action_id}/cancel", dependencies=[Depends(require_auth)])
def cancel_action(action_id: str) -> dict[str, Any]:
    ok = db.cancel_pending_action(action_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Pending action not found or already finalized.")
    return {"status": "cancelled", "action_id": action_id}


# --- Gmail OAuth Routes ---
@app.get("/api/v1/gmail/status", dependencies=[Depends(require_auth)])
def gmail_status() -> dict[str, Any]:
    return gmail_service.get_status()


@app.post("/api/v1/gmail/auth/start", dependencies=[Depends(require_auth)])
def gmail_auth_start() -> dict[str, Any]:
    try:
        return gmail_service.start_oauth()
    except GmailAuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/v1/gmail/oauth/callback", response_class=HTMLResponse)
def gmail_oauth_callback(
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
) -> HTMLResponse:
    if error:
        return HTMLResponse(
            f"""
            <html><body style="font-family:system-ui;background:#0b0f14;color:#e2e8f0;padding:40px;">
            <h2 style="color:#f87171;">Gmail Connection Cancelled</h2>
            <p>Google returned: <code>{error}</code></p>
            <p>You can close this tab and return to MILO.</p>
            </body></html>
            """,
            status_code=400,
        )
    if not code or not state:
        return HTMLResponse("Missing OAuth code or state.", status_code=400)
    try:
        res = gmail_service.handle_oauth_callback(code=code, state=state)
        return HTMLResponse(
            f"""
            <html><body style="font-family:system-ui;background:#0b0f14;color:#e2e8f0;padding:40px;">
            <h2 style="color:#2dd4bf;">MILO Mail Connected</h2>
            <p>Authorized mailbox: <strong>{res.get('email')}</strong></p>
            <p>You can close this tab and return to the MILO Chrome side panel.</p>
            <script>setTimeout(() => window.close(), 1800);</script>
            </body></html>
            """
        )
    except GmailAuthError as exc:
        return HTMLResponse(
            f"""
            <html><body style="font-family:system-ui;background:#0b0f14;color:#e2e8f0;padding:40px;">
            <h2 style="color:#f87171;">OAuth Verification Failed</h2>
            <p>{exc}</p>
            </body></html>
            """,
            status_code=400,
        )


@app.post("/api/v1/gmail/disconnect", dependencies=[Depends(require_auth)])
def gmail_disconnect() -> dict[str, Any]:
    return gmail_service.disconnect()


# --- Unified Capabilities, Documents & Exports ---
@app.get("/api/v1/capabilities", dependencies=[Depends(require_auth)])
def capabilities_endpoint() -> dict[str, Any]:
    return get_capability_catalog(settings, ai_provider, gmail_service)


@app.post("/api/v1/documents/extract", dependencies=[Depends(require_auth)])
def extract_document_endpoint(body: DocumentExtractRequest) -> dict[str, Any]:
    try:
        raw_bytes = base64.b64decode(body.content_base64, validate=True)
        extracted = extract_uploaded_document(body.filename, raw_bytes)
        return {"ok": True, "document": extracted}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Document extraction failed: {exc}") from exc


@app.get("/api/v1/exports/{filename}", dependencies=[Depends(require_auth)])
def download_export(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    target = (EXPORTS_DIR / safe_name).resolve()
    try:
        target.relative_to(EXPORTS_DIR.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="Invalid export path.") from exc
    if not target.is_file():
        raise HTTPException(status_code=404, detail="Exported file not found.")
    return FileResponse(path=str(target), filename=safe_name)


# --- Tasks & Daily Execution Plan ---
@app.get("/api/v1/tasks/plan", dependencies=[Depends(require_auth)])
def get_daily_plan_endpoint() -> dict[str, Any]:
    return build_daily_execution_plan(db)


@app.post("/api/v1/tasks/{task_id}/complete", dependencies=[Depends(require_auth)])
def complete_task_endpoint(task_id: str) -> dict[str, Any]:
    ok = complete_task(db, task_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"completed": True, "task_id": task_id}


# --- Contextual Memory ---
@app.get("/api/v1/memory/search", dependencies=[Depends(require_auth)])
def memory_search_endpoint(q: str, namespace: Optional[str] = None, limit: int = 5) -> dict[str, Any]:
    hits = orchestrator.memory.search(query=q, namespace=namespace, limit=limit)
    return {
        "query": q,
        "hits": [
            {
                "record_id": h.record_id,
                "namespace": h.namespace,
                "source_path": h.source_path,
                "content": h.content,
                "updated_at": h.updated_at,
            }
            for h in hits
        ],
    }


# --- Navigator Helpers ---
@app.post("/api/v1/navigator/parse", dependencies=[Depends(require_auth)])
def navigator_parse(body: NavigatorParseRequest) -> dict[str, Any]:
    parsed = parse_navigation_intent(
        user_query=body.query,
        site_hint=body.site,
        budget_inr=body.max_budget,
    )
    return {
        "site_domain": parsed.site_domain,
        "site_name": parsed.site_name,
        "query": parsed.query,
        "max_budget": parsed.max_budget,
        "currency": parsed.currency,
        "search_url": parsed.search_url,
        "approved": parsed.approved,
        "note": parsed.note,
    }


@app.post("/api/v1/navigator/compare", dependencies=[Depends(require_auth)])
def navigator_compare(body: NavigatorCompareRequest) -> dict[str, Any]:
    return build_grounded_comparison(
        captured_items=body.items,
        max_budget=body.max_budget,
        source_url=body.source_url,
    )
