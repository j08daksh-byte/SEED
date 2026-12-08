# MILO Hackathon Edition — Judging Demo Script (Dec 10, 2026)

## Pre-Flight (30 Seconds Before Demo)
1. Double-click **`start_milo.bat`** (or **`recover_milo.bat`** if port 8788 had a stale process) and note the printed **Local Pairing Token**.
2. Open Microsoft Edge (`edge://extensions` → **Developer mode** → **Load unpacked** → `extension/`) or Chrome (`chrome://extensions`).
3. Click the **MILO** toolbar icon, open **Settings (⚙)**, paste the **Local Pairing Token** once, and confirm `● Online` + `Mail: <test-email>` or `Mail: DEMO DATA`.

---

## 3-Minute Live Judging Flow

### 1. Hinglish & Zero-Token Intelligence + MILO Mail (45s)
- **Say / Type**: `"Namaste MILO kaise ho?"` → Instant `deterministic-local` reply (0 tokens).
- **Then**: `"Mere inbox mein important emails aur deadlines check karo"` (with live test Gmail or clearly labeled `DEMO DATA`).
- **Point out**: Inline Mailbox Results card → click **Draft Reply** → Editable Confirmation Card (`Confirm & Send` / `Save Draft` / `Cancel`) with SHA-256 execution receipt & duplicate-send prevention.

### 2. MILO Lens + Resume/Job Match + PDF Report + Email Draft (60s)
- Open a permitted job listing page, attach a sample Resume PDF via **📎**, and click **Capture Page**.
- **Prompt**: `"Compare my attached resume with this job role, build an interview prep PDF, and prepare an application email."`
- **Point out**:
  - Strict **Observed on Page** vs **MILO Analysis & Next Steps** grounding + `Readability.js` & `<UNTRUSTED_PAGE_CONTEXT>` injection protection.
  - Inline **Document Ready** card (click **Download PDF**) + inline **Editable Email Confirmation Card** (nothing sent without approval!).

### 3. MILO Navigator Bounded Shopping Research + Daily Plan (55s)
- **Prompt**: `"Amazon par ₹1500 ke andar best power bank find karo."`
- **Point out**: Parsed site (`Amazon India`), budget (`INR 1500`), click **Open & Research** (or **Capture Active Tab & Compare** once loaded) → `GROUNDED DOM` table with `In Budget` / `Over` badges and clickable product links (never bypassing CAPTCHAs or inventing prices!).
- **Quick Bonus**: `"Kal subah 11 baje interview schedule karo aur mera daily plan banao"` → **Calendar Card** (Google Calendar + `.ics`) + **Daily Execution Plan** card.

## Fallback Guarantee
- If internet/Groq or OAuth is unavailable on stage, MILO automatically keeps `DEMO DATA` clearly badged and deterministic Hinglish greetings + PDF/CSV/Planner + grounded DOM comparison operational.
