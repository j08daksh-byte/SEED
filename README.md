# MILO — Hackathon Edition

> **M**ultimodal-ready **I**ntelligent **L**ens & **O**rchestrator — a fast, grounded Chrome Manifest V3 Side Panel AI Companion powered by a local Python FastAPI backend, Groq structured tool calling, official Gmail OAuth 2.0, and SQLite.

## Key Capabilities
- **Phase 1 — Multilingual Companion**: Dark obsidian UI with subtle teal accents, streaming SSE responses, conversation history in SQLite, automatic capability routing, and fluent **English, Hindi (हिंदी), and Hinglish** support.
- **Phase 2 — MILO Mail**: Official Gmail API OAuth 2.0 integration (search, thread summaries, deadline/action extraction, draft creation/editing, editable send confirmation cards with duplicate-send protection, read/unread/archive/labels), plus explicit **Demo Mode** fallback when disconnected.
- **Phase 3 — MILO Lens**: User-authorized active-tab DOM capture (title, URL, selection, headings, visible text) with **Observed vs. AI Suggestions** grounding, graceful handling of tab switches / expired `activeTab` / restricted `chrome://` pages, honest text-only screenshot disclosure, and `<UNTRUSTED_PAGE_CONTEXT>` prompt-injection defense.
- **Phase 4 — MILO Navigator**: Understands natural-language shopping/search intents (e.g. `"Amazon par ₹1500 ke andar best power bank find karo"`), opens approved domain search URLs, and compares strictly observed DOM listings without inventing prices or bypassing CAPTCHAs.
- **Phase 5 — Combined Intelligence**: Multi-step tool workflows (e.g. LinkedIn job → skills → interview prep → editable application email confirmation).

---

## Quick Start (Windows)

### 1. Configure Environment
Copy `.env.example` to `.env` and add your `GROQ_API_KEY`:
```powershell
copy .env.example .env
```

### 2. Start Local Backend (One-Click)
Double-click **`start_milo.bat`** or run:
```powershell
.\start_milo.bat
```
This starts FastAPI on **`http://127.0.0.1:8788`** and automatically generates a local `X-MILO-Token` in `backend/data/.milo_token`.

### 3. Load Chrome Extension
1. Open `chrome://extensions` in Google Chrome.
2. Enable **Developer mode**.
3. Click **Load unpacked** and select the `extension/` folder.
4. Pin MILO and click its toolbar icon to open the persistent Side Panel.

### 4. (Optional) Connect Live Gmail OAuth 2.0
Follow [docs/GOOGLE_CLOUD_SETUP.md](docs/GOOGLE_CLOUD_SETUP.md) to add your Google Cloud OAuth credentials for a dedicated test mailbox. Until configured, MILO provides a clearly labeled **DEMO DATA** sandbox mailbox.

---

## Documentation & Previews
- [Architecture Overview](docs/ARCHITECTURE.md)
- [Google Cloud Gmail OAuth Setup](docs/GOOGLE_CLOUD_SETUP.md)
- [Live Demo Script](docs/DEMO_SCRIPT.md)
- [Build Tracker](docs/BUILD_TRACKER.md)
- [Reuse & Attribution Manifest](docs/REUSE_MANIFEST.md)
- [Original MILO Integration Matrix](docs/MILO_INTEGRATION_MATRIX.md)
- [Production Deployment Architecture & Guide](docs/PRODUCTION_DEPLOYMENT.md)

### Side Panel Previews
| Home & Quick Actions | LinkedIn Lens + Email Confirmation |
|---|---|
| ![MILO Home](docs/screenshots/milo_home.png) | ![MILO Workflow](docs/screenshots/milo_workflow.png) |

## Verification
Run the automated verification suite:
```powershell
python -m pytest -v tests/test_milo_backend.py
```
