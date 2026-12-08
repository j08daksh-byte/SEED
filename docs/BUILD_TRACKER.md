# MILO Hackathon Edition — Build Tracker

| Milestone | Phase | Status | Verification |
|---|---|---|---|
| M1 | Project Scaffold, SQLite & FastAPI Core | Done | `GET /health` 200, `401` auth guard, `403` origin guard |
| M2 | Provider-Independent AI Adapter (Groq + EN/HI/Hinglish) | Done | Live Groq streaming & tool calls (`openai/gpt-oss-120b`, `qwen/qwen3.8-27b`) |
| M3 | MILO Mail (Official Gmail OAuth 2.0 + Structured Tools + Confirmation Card) | Done | Verified editable confirmation card, idempotent duplicate-send prevention, OAuth error handling & Demo Mode |
| M4 | Chrome MV3 Extension + Side Panel UI + MILO Lens | Done | `node --check` passed on `background.js` & `sidepanel.js`; visual screenshots captured |
| M5 | MILO Navigator + Combined Multi-Step Workflows + Demo Mode | Done | Hinglish Navigator parse + grounded comparison + LinkedIn Lens → Prep → Email Confirm workflow passed |
| M6 | End-to-End Verification, Docs, Screenshots & Final Push | Done | 11+ `pytest` cases passed; live loopback server verified |
| M7 | Maximum Capability Expansion (PDF/CSV, Reports, Calendar, Form Assist, Multi-Provider) | Done | Verified `pypdf` extraction, `reportlab` PDF export, `.ics` + Google Cal, form assist, and capability catalog |

## Remaining Founder Setup Action (Optional for Live Gmail)
- Add Google Cloud OAuth 2.0 client credentials (`GOOGLE_CLIENT_ID` & `GOOGLE_CLIENT_SECRET` in `.env`, or `backend/data/credentials.json`) per [docs/GOOGLE_CLOUD_SETUP.md](GOOGLE_CLOUD_SETUP.md) to authorize a dedicated test Gmail mailbox. Until then, clearly labeled **DEMO DATA** mode is active.
