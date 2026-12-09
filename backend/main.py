"""MILO Hackathon Edition — Local FastAPI Backend on 127.0.0.1:8788."""

from __future__ import annotations

import base64
import hashlib
import html as html_lib
import ipaddress
import json
import re
import secrets
import shutil
import socket
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

import httpx

from email.utils import parseaddr

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.ai.registry import get_ai_provider
from backend.config import settings
from backend.db import Database
from backend.services.auth_service import (
    AuthenticatedUser,
    hash_password,
    issue_session_token,
    verify_password,
    verify_session_token,
)
from backend.services.capability_registry import get_capability_catalog
from backend.services.document_service import extract_uploaded_document, user_exports_dir
from backend.services.gmail_service import GmailAuthError, GmailService
from backend.services.navigator_service import build_grounded_comparison, parse_navigation_intent
from backend.services.orchestrator import ChatOrchestrator
from backend.services.planner_service import build_daily_execution_plan, complete_task
from backend.services.rate_limiter import rate_limiter
from backend.web.public_pages import (
    render_landing_page,
    render_privacy_policy,
    render_terms_of_service,
)

db = Database(settings.db_path)
ai_provider = get_ai_provider(settings)
gmail_service = GmailService(settings, db)
orchestrator = ChatOrchestrator(settings, db, ai_provider, gmail_service)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    startup_errors = settings.validate_production_startup()
    if startup_errors:
        raise RuntimeError("MILO production startup validation failed: " + " | ".join(startup_errors))
    yield


app = FastAPI(
    title="MILO Companion Backend",
    version="1.1.0",
    description="Dual-mode (local/production) FastAPI backend for MILO MV3 Side Panel Companion.",
    lifespan=lifespan,
)


def _is_allowed_origin(origin: Optional[str]) -> bool:
    if not origin:
        return True
    if not settings.is_production() and origin in ("http://127.0.0.1:8788", "http://localhost:8788"):
        return True
    if settings.public_base_url and origin == settings.public_base_url:
        return True
    if origin.startswith("chrome-extension://"):
        if settings.is_production() and not settings.allowed_extension_ids:
            return False
        if not settings.allowed_extension_ids:
            return True
        ext_id = origin.replace("chrome-extension://", "").split("/")[0]
        return ext_id in settings.allowed_extension_ids
    return False


app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^(chrome-extension://[a-z]{32}|https://[a-zA-Z0-9.-]+(:\d+)?|http://(127\.0\.0\.1|localhost):8788)$",
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-MILO-Token", "Authorization"],
)

_WEB_STATIC_DIR = Path(__file__).resolve().parent / "web" / "static"
if _WEB_STATIC_DIR.is_dir():
    app.mount("/web-assets", StaticFiles(directory=str(_WEB_STATIC_DIR)), name="web-assets")


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    if forwarded:
        return forwarded
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(key: str, max_requests: int, window_seconds: float) -> None:
    allowed, retry_after = rate_limiter.allow(key, max_requests=max_requests, window_seconds=window_seconds)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Retry in {retry_after}s.",
            headers={"Retry-After": str(retry_after)},
        )


def require_auth(
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_milo_token: Optional[str] = Header(default=None, alias="X-MILO-Token"),
) -> AuthenticatedUser:
    origin = request.headers.get("origin")
    if origin and not _is_allowed_origin(origin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin not allowed by MILO backend policy.",
        )

    # 1. Per-user signed Bearer session token (required in production; also accepted locally)
    if authorization and authorization.lower().startswith("bearer "):
        raw_jwt = authorization.split(" ", 1)[1].strip()
        user = verify_session_token(raw_jwt, settings.session_secret)
        if user is not None:
            if user.jti and db.is_token_revoked(user.jti):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session token has been signed out or revoked.",
                )
            return user
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Bearer session token.",
        )

    # 2. Local loopback X-MILO-Token (STRICTLY disabled in production mode)
    if settings.is_production():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Production mode requires a signed per-user Authorization: Bearer token.",
        )

    if not settings.api_token or not x_milo_token or not secrets.compare_digest(x_milo_token, settings.api_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid X-MILO-Token. Pair the extension in Settings.",
        )
    return AuthenticatedUser(user_id="local_default", email="local@milo.localhost", auth_mode="local_token")


# --- Request Models ---
class PairRequest(BaseModel):
    manual_token: Optional[str] = None


class UserAuthRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=200)
    password: str = Field(..., min_length=8, max_length=128)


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
    screenshot_data_url: Optional[str] = Field(default=None, max_length=3_000_000)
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


class PageContextSyncRequest(BaseModel):
    url: str = ""
    title: str = ""
    text: str = ""
    selection: str = ""
    headings: list[str] = Field(default_factory=list)
    pageKind: str = "webpage"
    extractedItems: list[dict[str, Any]] = Field(default_factory=list)


class NavigatorFetchPageRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2000)


# --- Public Website, Legal & Health Routes ---
@app.get("/", response_class=HTMLResponse)
def landing_page(request: Request) -> HTMLResponse:
    base = settings.public_base_url or str(request.base_url).rstrip("/")
    return HTMLResponse(render_landing_page(base))


@app.get("/privacy", response_class=HTMLResponse)
def privacy_page(request: Request) -> HTMLResponse:
    base = settings.public_base_url or str(request.base_url).rstrip("/")
    return HTMLResponse(render_privacy_policy(base))


@app.get("/terms", response_class=HTMLResponse)
def terms_page(request: Request) -> HTMLResponse:
    base = settings.public_base_url or str(request.base_url).rstrip("/")
    return HTMLResponse(render_terms_of_service(base))


@app.get("/ready")
def readiness_check() -> dict[str, Any]:
    try:
        with db.connect() as conn:
            conn.execute("SELECT 1").fetchone()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database not ready: {exc}") from exc
    caps = ai_provider.capabilities()
    return {
        "ready": True,
        "env": settings.env,
        "db": "ok",
        "ai_configured": caps.configured,
    }


@app.get("/health")
def health() -> dict[str, Any]:
    caps = ai_provider.capabilities()
    return {
        "status": "ok",
        "service": "milo-companion-backend",
        "env": settings.env,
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
        "env": settings.env,
        "auth_mode": "bearer_user_session" if settings.is_production() else "local_token",
        "pairing_required": True,
        "allowed_extension_ids_configured": bool(settings.allowed_extension_ids),
        "token_file_hint": None if settings.is_production() else "backend/data/.milo_token",
    }


@app.post("/api/v1/auth/register")
def register_user(request: Request, body: UserAuthRequest) -> dict[str, Any]:
    origin = request.headers.get("origin")
    if origin and not _is_allowed_origin(origin):
        raise HTTPException(status_code=403, detail="Origin not allowed.")
    _enforce_rate_limit(f"auth:{_client_ip(request)}", max_requests=15, window_seconds=60.0)
    _, parsed_addr = parseaddr(body.email.strip())
    if not parsed_addr or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", parsed_addr):
        raise HTTPException(status_code=400, detail="Valid email address required.")
    if db.get_user_by_email(parsed_addr):
        raise HTTPException(status_code=409, detail="Account already exists for this email.")
    user = db.create_user(parsed_addr, hash_password(body.password))
    token = issue_session_token(user["id"], user["email"], settings.session_secret)
    db.log_event("user_registered", {"user_id": user["id"]})
    return {"user_id": user["id"], "email": user["email"], "access_token": token, "token_type": "bearer"}


@app.post("/api/v1/auth/login")
def login_user(request: Request, body: UserAuthRequest) -> dict[str, Any]:
    origin = request.headers.get("origin")
    if origin and not _is_allowed_origin(origin):
        raise HTTPException(status_code=403, detail="Origin not allowed.")
    _enforce_rate_limit(f"auth:{_client_ip(request)}", max_requests=15, window_seconds=60.0)
    user = db.get_user_by_email(body.email)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = issue_session_token(user["id"], user["email"], settings.session_secret)
    db.log_event("user_logged_in", {"user_id": user["id"]})
    return {"user_id": user["id"], "email": user["email"], "access_token": token, "token_type": "bearer"}


@app.post("/api/v1/auth/logout")
def logout_user(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    if user.jti:
        db.revoke_token(user.jti, user.exp)
    db.log_event("user_logged_out", {"user_id": user.user_id})
    return {"logged_out": True}


@app.delete("/api/v1/account")
def delete_account(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    """Delete user's conversations, Gmail tokens, memory, exports, tasks, settings, and account."""
    if user.jti:
        db.revoke_token(user.jti, user.exp)
    gmail_service.disconnect(user_id=user.user_id)
    orchestrator.memory.delete_user_memory(user.user_id)
    if user.user_id != "local_default":
        exp_dir = user_exports_dir(user.user_id)
        if exp_dir.exists():
            shutil.rmtree(exp_dir, ignore_errors=True)
        tok_dir = gmail_service._token_path_for_user(user.user_id).parent
        if tok_dir.exists():
            shutil.rmtree(tok_dir, ignore_errors=True)
    db.delete_user_data(user.user_id)
    db.log_event("account_deleted", {"user_id": user.user_id})
    return {"deleted": True, "user_id": user.user_id}


@app.post("/api/v1/auth/pair")
def pair_extension(request: Request, body: PairRequest) -> dict[str, Any]:
    """
    Local-only single-user pairing. Disabled in production mode (use /api/v1/auth/register or /login).
    """
    if settings.is_production():
        raise HTTPException(
            status_code=403,
            detail="Shared token pairing is disabled in production. Sign in via /api/v1/auth/login or /register.",
        )
    _enforce_rate_limit(f"auth:{_client_ip(request)}", max_requests=15, window_seconds=60.0)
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
@app.get("/api/v1/config/status")
async def config_status(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    caps = ai_provider.capabilities()
    gmail_status = gmail_service.get_status(user_id=user.user_id)
    c_key, _ = gmail_service._consent_keys(user.user_id)
    active_model = db.get_user_setting(user.user_id, "active_model") or caps.default_model
    preferred_language = db.get_user_setting(user.user_id, "preferred_language", "auto")
    demo_mode = db.get_user_bool_setting(user.user_id, "demo_mode", gmail_service.is_demo_enabled())
    return {
        "user": {"user_id": user.user_id, "email": user.email, "auth_mode": user.auth_mode},
        "env": settings.env,
        "ai": {
            "provider": caps.provider_name,
            "configured": caps.configured,
            "default_model": active_model,
            "fallback_model": caps.fallback_model,
            "supports_streaming": caps.supports_streaming,
            "supports_tool_calling": caps.supports_tool_calling,
            "supports_vision": caps.supports_vision,
            "vision_model": caps.vision_model,
            "status_note": caps.status_note,
        },
        "gmail": gmail_status,
        "quota": db.get_quota_summary(provider=caps.provider_name or "groq", user_id=user.user_id),
        "preferences": {
            "mailbox_ai_consent": db.get_bool_setting(c_key, False),
            "demo_mode": demo_mode,
            "preferred_language": preferred_language,
            "active_model": active_model,
        },
    }


@app.post("/api/v1/config/preferences")
def update_preferences(body: PreferencesUpdate, user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    if body.mailbox_ai_consent is not None:
        gmail_stat = gmail_service.get_status(user_id=user.user_id)
        c_key, e_key = gmail_service._consent_keys(user.user_id)
        db.set_setting(c_key, "true" if body.mailbox_ai_consent else "false")
        if body.mailbox_ai_consent and gmail_stat.get("email"):
            db.set_setting(e_key, str(gmail_stat["email"]))
        db.log_event(
            "mailbox_ai_consent_updated",
            {"user_id": user.user_id, "consent": body.mailbox_ai_consent, "email": gmail_stat.get("email")},
        )
    if body.demo_mode is not None:
        db.set_user_setting(user.user_id, "demo_mode", "true" if body.demo_mode else "false")
    if body.preferred_language is not None and body.preferred_language in ("auto", "en", "hi", "hinglish"):
        db.set_user_setting(user.user_id, "preferred_language", body.preferred_language)
    if body.active_model is not None and body.active_model.strip():
        db.set_user_setting(user.user_id, "active_model", body.active_model.strip())
    if body.groq_api_key is not None and body.groq_api_key.strip() and not settings.is_production():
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
@app.get("/api/v1/conversations")
def list_conversations(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    return {"conversations": db.list_conversations(limit=30, user_id=user.user_id)}


@app.post("/api/v1/conversations")
def create_conversation(body: CreateConversationRequest, user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    return {"conversation": db.create_conversation(title=body.title, language_pref=body.language_pref, user_id=user.user_id)}


@app.get("/api/v1/conversations/{conversation_id}")
def get_conversation(conversation_id: str, user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    conv = db.get_conversation(conversation_id, user_id=user.user_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"conversation": conv, "messages": db.get_messages(conversation_id, limit=60)}


@app.delete("/api/v1/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    deleted = db.delete_conversation(conversation_id, user_id=user.user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True}


# --- Streaming Chat & Tool Orchestration ---
@app.post("/api/v1/chat/stream")
async def chat_stream(
    request: Request,
    body: ChatStreamRequest,
    user: AuthenticatedUser = Depends(require_auth),
) -> StreamingResponse:
    _enforce_rate_limit(f"chat:{user.user_id}", max_requests=30, window_seconds=60.0)
    generator = orchestrator.stream_turn(
        conversation_id=body.conversation_id,
        user_message=body.message,
        language_pref=body.language_pref,
        page_context=body.page_context,
        attached_document=body.attached_document,
        screenshot_attached=body.screenshot_attached,
        screenshot_data_url=body.screenshot_data_url,
        model_override=body.model_override,
        user_id=user.user_id,
        is_cancelled=request.is_disconnected,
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
@app.post("/api/v1/actions/{action_id}/confirm")
def confirm_action(
    action_id: str,
    body: ConfirmActionRequest,
    user: AuthenticatedUser = Depends(require_auth),
) -> dict[str, Any]:
    existing = db.get_pending_action(action_id, user_id=user.user_id)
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
    current_gmail = gmail_service.get_status(user_id=user.user_id)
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
                        user_id=user.user_id,
                    )
                else:
                    res = gmail_service.create_draft(
                        to=final_to,
                        subject=final_subject,
                        body=final_body,
                        thread_id=payload.get("thread_id"),
                        user_id=user.user_id,
                    )
                db.complete_pending_action(action_id, "pending", res, updated_payload=updated_payload)
                return {"status": "draft_saved", "action_id": action_id, "result": res}

            res = gmail_service.send_message(
                to=final_to,
                subject=final_subject,
                body=final_body,
                thread_id=payload.get("thread_id"),
                in_reply_to=payload.get("in_reply_to"),
                user_id=user.user_id,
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
                user_id=user.user_id,
            )
            db.complete_pending_action(action_id, "completed", res)
            db.log_event("gmail_labels_confirmed", {"action_id": action_id, "mode": res.get("mode")})
            return {"status": "completed", "action_id": action_id, "result": res}

        db.complete_pending_action(action_id, "failed", {"error": f"Unknown action type: {action_type}"})
        raise HTTPException(status_code=400, detail=f"Unsupported action type: {action_type}")
    except GmailAuthError as exc:
        db.complete_pending_action(action_id, "failed", {"error": str(exc)})
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/actions/{action_id}/cancel")
def cancel_action(action_id: str, user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    existing = db.get_pending_action(action_id, user_id=user.user_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Pending action not found.")
    ok = db.cancel_pending_action(action_id)
    if not ok:
        raise HTTPException(status_code=409, detail="Pending action already finalized.")
    return {"status": "cancelled", "action_id": action_id}


# --- Gmail OAuth Routes ---
@app.get("/api/v1/gmail/status")
def gmail_status(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    return gmail_service.get_status(user_id=user.user_id)


@app.post("/api/v1/gmail/auth/start")
def gmail_auth_start(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    try:
        return gmail_service.start_oauth(user_id=user.user_id)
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


@app.post("/api/v1/gmail/disconnect")
def gmail_disconnect(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    return gmail_service.disconnect(user_id=user.user_id)


# --- Unified Capabilities, Documents & Exports ---
@app.get("/api/v1/capabilities")
def capabilities_endpoint(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    return get_capability_catalog(settings, ai_provider, gmail_service, user_id=user.user_id)


@app.post("/api/v1/documents/extract")
def extract_document_endpoint(
    body: DocumentExtractRequest,
    user: AuthenticatedUser = Depends(require_auth),
) -> dict[str, Any]:
    _enforce_rate_limit(f"docs:{user.user_id}", max_requests=20, window_seconds=60.0)
    try:
        raw_bytes = base64.b64decode(body.content_base64, validate=True)
        extracted = extract_uploaded_document(body.filename, raw_bytes)
        return {"ok": True, "document": extracted}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Document extraction failed: {exc}") from exc


@app.get("/api/v1/exports/{filename}")
def download_export(filename: str, user: AuthenticatedUser = Depends(require_auth)) -> FileResponse:
    safe_name = Path(filename).name
    base_dir = user_exports_dir(user.user_id).resolve()
    target = (base_dir / safe_name).resolve()
    try:
        target.relative_to(base_dir)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="Invalid export path.") from exc
    if not target.is_file():
        raise HTTPException(status_code=404, detail="Exported file not found.")
    return FileResponse(path=str(target), filename=safe_name)


# --- Tasks & Daily Execution Plan ---
@app.get("/api/v1/tasks/plan")
def get_daily_plan_endpoint(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    return build_daily_execution_plan(db, user_id=user.user_id)


@app.post("/api/v1/tasks/{task_id}/complete")
def complete_task_endpoint(task_id: str, user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    ok = complete_task(db, task_id, user_id=user.user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"completed": True, "task_id": task_id}


# --- Contextual Memory ---
@app.get("/api/v1/memory/search")
def memory_search_endpoint(
    q: str,
    namespace: Optional[str] = None,
    limit: int = 5,
    user: AuthenticatedUser = Depends(require_auth),
) -> dict[str, Any]:
    hits = orchestrator.memory.search(query=q, namespace=namespace, limit=limit, user_id=user.user_id)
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


# --- Cross-Surface Tab Context Sync (Extension <-> Web Workspace) ---
@app.post("/api/v1/context/latest")
def save_latest_context(
    body: PageContextSyncRequest,
    user: AuthenticatedUser = Depends(require_auth),
) -> dict[str, Any]:
    payload = {
        "url": body.url[:2000],
        "title": body.title[:300],
        "text": body.text[:8000],
        "selection": body.selection[:2000],
        "headings": [str(h)[:180] for h in body.headings[:15]],
        "pageKind": body.pageKind[:40] or "webpage",
        "extractedItems": body.extractedItems[:10],
        "synced_at": datetime.now(timezone.utc).isoformat(),
    }
    db.set_user_setting(user.user_id, "latest_page_context", json.dumps(payload, ensure_ascii=False))
    if payload["url"]:
        db.log_event("context_synced", {"user_id": user.user_id, "url": payload["url"], "title": payload["title"]})
    return {"synced": True, "url": payload["url"], "title": payload["title"], "synced_at": payload["synced_at"]}


@app.get("/api/v1/context/latest")
def get_latest_context(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    raw = db.get_user_setting(user.user_id, "latest_page_context")
    if not raw:
        return {"context": None}
    try:
        return {"context": json.loads(raw)}
    except Exception:
        return {"context": None}


@app.delete("/api/v1/context/latest")
def clear_latest_context(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    db.set_user_setting(user.user_id, "latest_page_context", "")
    return {"cleared": True}


def _assert_safe_public_url(raw_url: str) -> str:
    parsed = urlparse(raw_url.strip())
    if parsed.scheme != "https" or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Only public https:// URLs are supported.")
    host = (parsed.hostname or "").lower()
    if not host or host in ("localhost", "127.0.0.1", "0.0.0.0", "::1") or host.endswith(".local"):
        raise HTTPException(status_code=403, detail="Local or internal hosts cannot be fetched.")
    try:
        addrs = socket.getaddrinfo(host, None)
        for addr in addrs:
            ip = ipaddress.ip_address(addr[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                raise HTTPException(status_code=403, detail="Private network addresses are blocked.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not resolve hostname: {exc}") from exc
    return parsed.geturl()


@app.post("/api/v1/navigator/fetch-page")
async def navigator_fetch_page(
    body: NavigatorFetchPageRequest,
    user: AuthenticatedUser = Depends(require_auth),
) -> dict[str, Any]:
    _enforce_rate_limit(f"fetch:{user.user_id}", max_requests=15, window_seconds=60.0)
    safe_url = _assert_safe_public_url(body.url)
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, max_redirects=3) as client:
            resp = await client.get(safe_url, headers={"User-Agent": "MILO-Companion/1.1"})
            if resp.status_code >= 400:
                raise HTTPException(status_code=502, detail=f"Remote site returned HTTP {resp.status_code}.")
            final_url = _assert_safe_public_url(str(resp.url))
            raw_html = resp.text[:250_000]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch page: {exc}") from exc

    m_title = re.search(r"<title[^>]*>([\s\S]*?)</title>", raw_html, flags=re.I)
    title = html_lib.unescape(re.sub(r"\s+", " ", m_title.group(1))).strip()[:240] if m_title else final_url
    headings = [
        html_lib.unescape(re.sub(r"<[^>]+>|\s+", " ", h)).strip()[:140]
        for h in re.findall(r"<h[1-3][^>]*>([\s\S]*?)</h[1-3]>", raw_html, flags=re.I)[:12]
    ]
    headings = [h for h in headings if h]
    cleaned = re.sub(r"<(script|style|noscript|svg)[^>]*>[\s\S]*?</\1>", " ", raw_html, flags=re.I)
    cleaned = html_lib.unescape(re.sub(r"<[^>]+>", " ", cleaned))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()[:7500]
    page = {
        "url": final_url,
        "title": title,
        "text": cleaned,
        "selection": "",
        "headings": headings,
        "pageKind": "webpage",
        "extractedItems": [],
    }
    db.set_user_setting(user.user_id, "latest_page_context", json.dumps({**page, "synced_at": datetime.now(timezone.utc).isoformat()}, ensure_ascii=False))
    db.log_event("page_fetched", {"user_id": user.user_id, "url": final_url, "title": title})
    return {"ok": True, "page": page}


@app.get("/api/v1/audit/permissions")
def permissions_and_logs(user: AuthenticatedUser = Depends(require_auth)) -> dict[str, Any]:
    """Return user-scoped site permissions/fetches, mailbox threads log, and recent action audit log."""
    gmail_status = gmail_service.get_status(user_id=user.user_id)
    logged_emails: list[dict[str, Any]] = []
    if gmail_status.get("connected") or gmail_status.get("demo_mode"):
        try:
            mail_res = gmail_service.search_messages(query="in:inbox", max_results=8, user_id=user.user_id)
            logged_emails = [
                {
                    "id": m.get("id", ""),
                    "subject": m.get("subject", "(No subject)"),
                    "from": m.get("from", ""),
                    "date": m.get("date", ""),
                    "unread": bool(m.get("unread")),
                }
                for m in (mail_res.get("results") or [])[:8]
            ]
        except Exception:
            logged_emails = []

    raw_ctx = db.get_user_setting(user.user_id, "latest_page_context")
    active_ctx = None
    if raw_ctx:
        try:
            parsed_ctx = json.loads(raw_ctx)
            active_ctx = {
                "url": parsed_ctx.get("url", ""),
                "title": parsed_ctx.get("title", ""),
                "synced_at": parsed_ctx.get("synced_at", ""),
            }
        except Exception:
            active_ctx = None

    fetched_sites: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    audit_events: list[dict[str, Any]] = []
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT event_type, detail_json, created_at FROM audit_log ORDER BY id DESC LIMIT 80"
        ).fetchall()
    for r in rows:
        try:
            detail = json.loads(r["detail_json"] or "{}")
        except Exception:
            detail = {}
        ev_uid = detail.get("user_id")
        if ev_uid is not None and ev_uid != user.user_id:
            continue
        if user.user_id != "local_default" and ev_uid != user.user_id:
            continue
        if r["event_type"] in ("context_synced", "page_fetched") and detail.get("url"):
            u = str(detail["url"])
            if u not in seen_urls and len(fetched_sites) < 12:
                seen_urls.add(u)
                fetched_sites.append({
                    "url": u,
                    "title": str(detail.get("title") or u),
                    "source": "Extension Sync" if r["event_type"] == "context_synced" else "Web Fetch",
                    "at": r["created_at"],
                })
        if len(audit_events) < 20:
            safe_detail = {k: v for k, v in detail.items() if k not in ("user_id", "api_token", "access_token")}
            audit_events.append({
                "event": r["event_type"],
                "detail": safe_detail,
                "at": r["created_at"],
            })

    caps = ai_provider.capabilities()
    q_sum = db.get_quota_summary(caps.provider_name, user_id=user.user_id)
    today_reqs = max(int(q_sum.get("day_requests") or 0), int(q_sum.get("user_day_requests") or 0))
    today_tokens = max(int(q_sum.get("day_tokens") or 0), int(q_sum.get("user_day_tokens") or 0))
    token_limit = int(q_sum.get("max_tpd") or q_sum.get("user_max_tpd") or 160000)
    req_limit = int(q_sum.get("max_rpd") or q_sum.get("user_max_rpd") or 800)
    return {
        "gmail": gmail_status,
        "logged_emails": logged_emails,
        "active_synced_tab": active_ctx,
        "fetched_sites": fetched_sites,
        "audit_events": audit_events,
        "acquired_points": 1000 + int(q_sum.get("user_day_requests") or 0) * 25 + len(fetched_sites) * 15,
        "quota": {
            "remaining_tokens": max(0, token_limit - today_tokens),
            "daily_token_limit": token_limit,
            "user_day_tokens": today_tokens,
            "remaining_requests": max(0, req_limit - today_reqs),
            "daily_request_limit": req_limit,
        },
    }
