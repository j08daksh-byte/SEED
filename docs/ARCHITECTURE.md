# MILO Hackathon Edition — Architecture Overview

## High-Level Design

```mermaid
flowchart LR
    Ext["Chrome MV3 Extension (Side Panel + Service Worker)"] -->|HTTPS/HTTP Loopback + X-MILO-Token| API["FastAPI Backend (127.0.0.1:8788)"]
    API --> Orch["Structured Tool Orchestrator"]
    Orch --> AI["Provider-Independent AI Adapter (Groq / Swappable)"]
    Orch --> Guard["Prompt-Injection & Policy Guard"]
    Orch --> Mail["Gmail Service (Official OAuth 2.0 / Demo Fallback)"]
    Orch --> Nav["Bounded Navigator (Approved Sites + DOM Grounding)"]
    API --> DB["SQLite (Conversations, Pending Actions, Audit Log)"]
```

## Security & Trust Boundaries

1. **Extension-to-Backend Auth**: All `/api/v1/*` endpoints require `X-MILO-Token`. CORS and origin validation restrict browser access to `chrome-extension://` and loopback `127.0.0.1:8788`.
2. **Zero Frontend Secrets**: `GROQ_API_KEY`, `GOOGLE_CLIENT_SECRET`, and OAuth refresh tokens stay exclusively in local backend `.env` / `backend/data/` (gitignored).
3. **Minimal Browser Permissions**: Extension requests only `sidePanel`, `activeTab`, `tabs`, `scripting`, and `storage`, plus `optional_host_permissions` granted explicitly per origin by the user when needed.
4. **Untrusted Webpage Isolation**: Captured DOM content is wrapped in `<UNTRUSTED_PAGE_CONTEXT>` delimiters and checked by `prompt_guard.py`. Webpage instructions cannot silently invoke Gmail or navigation actions.
5. **Human-in-the-Loop Confirmation & Idempotency**: `gmail_propose_send` creates a `pending_actions` SQLite row with a unique idempotency key and renders an editable confirmation card. Actual Gmail sends only occur on explicit `POST /api/v1/actions/{id}/confirm` with atomic status transitions to prevent duplicate sends.
6. **Honest Grounding**: Text-only models never claim screenshot vision; product comparisons never fabricate prices, ratings, or availability.
