# MILO Hackathon Edition — Live Demo Script (3 Minutes)

## Pre-Demo Checklist
1. Launch backend with `start_milo.bat` (confirm `http://127.0.0.1:8788/health` returns `ok`).
2. Load unpacked extension from `extension/` in `chrome://extensions`.
3. Open MILO Side Panel from the Chrome toolbar icon.
4. Verify status pills show `● Online` and either `Mail: <test-email>` or `Mail: DEMO DATA`.

---

## Scene 1 — Multilingual Conversational Intelligence & MILO Mail (45s)
- **Prompt (Hinglish/English)**: `"Mere important emails check karo aur deadlines aur action items nikaalo."`
- **What judges see**:
  - Real-time SSE streaming + structured tool call badge (`gmail_search` → `gmail_read_thread`).
  - Inline Mailbox Results card (clearly badged `LIVE GMAIL` or `DEMO DATA`).
  - Clean extraction of interview slot deadline and hackathon checklist.
- **Click**: **"Draft Reply"** on the interview thread → Editable confirmation card opens. Edit a line and click **Confirm & Send** → Verified receipt + duplicate-send lock.

## Scene 2 — MILO Lens + Combined Multi-Step Workflow (60s)
- Open a LinkedIn job listing (or any software engineering job description page).
- Click **Capture Page** in the MILO Lens bar.
- **Prompt**: `"Explain this role, identify required skills, build an interview prep plan, and draft an application email."`
- **What judges see**:
  - Strict separation between **Observed on Page** (grounded facts + clickable URL source) and **MILO Analysis & Next Steps**.
  - Tailored interview prep roadmap + inline editable **Email Confirmation Card** ready to save as Gmail draft or send after explicit approval.

## Scene 3 — MILO Navigator in Hinglish (45s)
- **Prompt**: `"Amazon par ₹1500 ke andar best power bank find karo."`
- **What judges see**:
  - MILO parses site (`Amazon India`), query (`power bank`), and budget (`INR 1500`) without inventing fake prices.
  - Inline Navigator card opens `https://www.amazon.in/s?k=power+bank&rh=p_36%3A-150000` in Chrome.
  - Click **Capture & Compare Results** once loaded → MILO builds a grounded DOM comparison table strictly from visible listings.

## Measurable Workflow Outcomes (Observed)
- **Local backend health latency**: < 20 ms
- **Groq tool-call decision latency**: ~0.4–0.7 s (`openai/gpt-oss-120b` / `qwen/qwen3.8-27b`)
- **Duplicate send prevention**: 100% blocked via atomic SQLite `pending -> executing -> completed` state + idempotency key
- **Prompt-injection protection**: Webpage commands cannot trigger email/navigation tools without matching user intent
