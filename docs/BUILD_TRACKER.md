# MILO Hackathon Edition — Build Tracker

| Milestone | Phase | Status | Verification |
|---|---|---|---|
| M1 | Project Scaffold, SQLite & FastAPI Core | Done | `GET /health` 200, `401` auth guard, `403` origin & pairing guard |
| M2 | Provider-Independent AI Adapter (Groq + EN/HI/Hinglish) | Done | `groq==1.7.0` (`AsyncGroq`), `ALLOWED_FREE_MODELS` guard, `max_retries=0`, SQLite quota ledger |
| M3 | MILO Mail (Gmail OAuth 2.0 + Draft Lifecycle + Bound Confirmations) | Implemented (Demo Verified; Live OAuth Pending Founder Credentials) | Verified editable confirmation card, mode/account/expiry binding, idempotent duplicate-send lock, SHA-256 receipts, threaded reply & draft lifecycle in Demo Mode |
| M4 | Chrome MV3 Extension + Side Panel UI + MILO Lens | Done | Loaded unpacked MV3 extension in Microsoft Edge via CDP (`dadmlpnkgbcnlieacncnalilhfbgfiga`); verified strict pairing, Readability + DOMPurify, stale-context & permission recovery |
| M5 | MILO Navigator + Combined Multi-Step Workflows + Demo Mode | Done | Bounded `Open & Research` workflow, CAPTCHA non-bypass guard, Hinglish budget comparison (`In Budget` / `Over`), LinkedIn Lens → Email Confirm |
| M6 | Packaging, Docs & Real Extension Screenshots | Done | `start_milo.bat`, `README.md`, `ARCHITECTURE.md`, `GOOGLE_CLOUD_SETUP.md`, `DEMO_SCRIPT.md`, genuine Edge MV3 screenshots |
| M7 | Maximum Capability Expansion (PDF/CSV, Reports, Calendar, Form Assist, Voice, Memory) | Done | Verified `pypdf` extraction, `reportlab` PDF export, Hinglish `.ics` + Google Cal, FTS5 memory, secret redactor, and form assist |
| M8 | Original MILO Intelligence & Autonomy Integration (Matrix, Daily Planner, Dedup, Auto-Memory) | Done | Created [MILO_INTEGRATION_MATRIX.md](MILO_INTEGRATION_MATRIX.md); verified multi-step tool loop, Hinglish P0–P3 daily schedule, `ToolCallDeduplicator`, and auto FTS5 retrieval |
| M9 | **Presentation Stability & Acceptance Gate (`v1.0.0-presentation-freeze`)** | **FROZEN ON `main`** | Atomic `BEGIN IMMEDIATE` quota reservation (`max_retries=0`), strict free-tier eligibility, cross-account/disconnect/provider mail isolation, CRLF-validated SHA-256 receipts, Edge MV3 backend-restart & continuity verified, `recover_milo.bat` + judging [DEMO_SCRIPT.md](DEMO_SCRIPT.md) |
| M10 | **Production Deployment Foundation (`feat/production-foundation`)** | **Implemented / Ready for Provisioning** | Per-user `scrypt` + HMAC Bearer JWT isolation, production fail-closed startup checks, `extension/config.js` + `scripts/build_extension.py`, Postgres DDL (`001_initial_pg.sql`), `Dockerfile`, `render.yaml`, `fly.toml`, and [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md) |
| M11 | **Production Intelligence & Multi-User Security (`feat/production-foundation`)** | **Done** | Fernet-encrypted per-user Gmail OAuth tokens (`token_crypto.py`), `jti` session revocation (`/api/v1/auth/logout`), full `DELETE /api/v1/account` data wipe, per-user + global atomic quotas, sliding-window rate limiting (`429`), per-user export/task/setting/memory isolation, Google API Limited-Use gate (`MILO_PROVIDER_NO_TRAINING_CONFIRMED`), multimodal `image_url` support, and adversarial Alice-vs-Bob verification (`15 passed`) |

## Feature Freeze Policy (Dec 10, 2026 Presentation)
- **Status**: `FEATURE FROZEN` at `v1.0.0-presentation-freeze`. Only critical reliability fixes permitted prior to presentation.
- **Unresolved External Blocker**: Live Google Gmail OAuth client credentials (`GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` or `backend/data/credentials.json`) must be supplied by the founder for live test-mailbox authorization per [GOOGLE_CLOUD_SETUP.md](GOOGLE_CLOUD_SETUP.md). Clearly labeled **DEMO DATA** offline fallback remains ready.

## Remaining Blocker / Founder Action Required
- **Live Gmail API OAuth Verification**: `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` (or `backend/data/credentials.json`) are not yet provided in this workspace. Add test mailbox OAuth credentials per [GOOGLE_CLOUD_SETUP.md](GOOGLE_CLOUD_SETUP.md), connect via **Settings → Connect Gmail**, grant mailbox AI consent, and run a controlled live read/draft/send test on your authorized test Gmail account.
