# MILO Consolidated Production Readiness Checklist

> **Honest Release State:** MILO's production architecture, security isolation, public legal web routes, MV3 store packaging, and tests are complete on `feat/production-foundation`. **Google OAuth verification, Chrome Web Store / Edge Add-ons store approvals, and live cloud deployment have NOT yet been executed or approved.**

---

## 1. Engineering & Security Controls (Verified in Repo)

- [x] **Dec 10 Presentation Freeze Preserved**: `main` remains untouched at commit `ae5c8ac` / tag `v1.0.0-presentation-freeze`.
- [x] **Multi-User Auth & Revocation**: `scrypt` password hashing, signed HS256 JWT with `jti` revocation (`POST /api/v1/auth/logout`), and complete data wipe (`DELETE /api/v1/account`).
- [x] **Encrypted OAuth Storage**: Per-user Fernet encryption (`gmail_token.enc`) with immediate purge on disconnect/deletion.
- [x] **Strict Cross-User Isolation**: Per-user scoping across conversations, pending confirmations, tasks, settings, FTS5 memory, quotes, and file exports.
- [x] **Abuse & Cost Controls**: Sliding-window rate limiting (`429` + `Retry-After`) + dual per-user/global atomic quota checks + strict zero-spend allowlists (`max_retries=0`).
- [x] **Google API Limited-Use Gate**: `verify_provider_mailbox_compliance` blocks restricted live Gmail contents unless `MILO_PROVIDER_NO_TRAINING_CONFIRMED=true` or local loopback Ollama is active.
- [x] **Public Legal & Health Endpoints**: `GET /`, `GET /privacy`, `GET /terms`, `GET /health`, and `GET /ready` served directly without authentication.
- [x] **Product UI & Onboarding**: Live 3-step onboarding card, interactive Capabilities Discovery drawer synced from `/api/v1/capabilities`, SHA-256 send receipts, responsive 320px+ layout, Privacy/Terms links, Sign Out & Delete Account UI.
- [x] **MV3 Store Packaging CLI**: `scripts/build_extension.py --target all` produces `dist/milo-chrome-mv3-prod.zip` and `dist/milo-edge-mv3-prod.zip` with HTTPS `homepage_url` and zero localhost permissions.

---

## 2. Only Genuinely Necessary Founder Actions Before Public Launch

Complete these manual external steps in order when ready to publish:

1. **Provision Durable Storage (`MILO_DATA_DIR`) & Verified AI Provider**
   - Mount a persistent volume at `/var/data` (`MILO_DATA_DIR=/var/data`) for SQLite (`backend/db.py` blocks ephemeral storage and rejects un-wired `postgresql://` `DATABASE_URL` strings cleanly).
   - Ensure your active `GROQ_API_KEY` (or zero-retention provider agreement) satisfies zero-training terms if enabling `MILO_PROVIDER_NO_TRAINING_CONFIRMED=true` for live Gmail users.

2. **Deploy Hosted Backend on Render**
   - Connect branch `feat/production-foundation` on [Render](https://render.com/) using `render.yaml`.
   - Configure required environment variables (`MILO_PUBLIC_BASE_URL`, `MILO_SESSION_SECRET`, `DATABASE_URL`, `GROQ_API_KEY`, `MILO_SUPPORT_EMAIL`) cleanly per `.env.production.example`.
   - Confirm `GET https://<your-domain>/ready`, `/privacy`, and `/terms` return HTTP `200` in an Incognito browser window.

3. **Verify Domain Ownership (Google Search Console)**
   - Bind your custom domain (or copy Search Console HTML meta tag token into `MILO_SITE_VERIFICATION_TOKEN` in Render env vars) and verify domain ownership cleanly before OAuth submission.

4. **Configure & Submit Google OAuth 2.0 Verification (Gmail `gmail.modify`)**
   - Configure OAuth consent screen using the exact URLs in [OAUTH_VERIFICATION_AND_SCOPES.md](OAUTH_VERIFICATION_AND_SCOPES.md).
   - Add `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URI=https://<your-domain>/api/v1/gmail/oauth/callback` to Render env vars.
   - Perform live OAuth authorization + read/draft/send/disconnect test on your authorized test Gmail account.
   - Prepare the English screencast video and initiate Google Trust & Safety + CASA Tier 2/AL2 assessment before publishing externally.

5. **Build & Submit Chrome Web Store & Microsoft Edge Add-ons Packages**
   - Build store zips pointing at your live HTTPS domain:
     ```powershell
     python scripts/build_extension.py --env production --api-url https://<your-domain> --target all
     ```
   - Register Chrome Web Store Developer (\$5 USD one-time fee) & Microsoft Partner Center (free), upload `dist/milo-chrome-mv3-prod.zip` and `dist/milo-edge-mv3-prod.zip` per [STORE_SUBMISSION_GUIDE.md](STORE_SUBMISSION_GUIDE.md).
   - Add the issued 32-character Chrome and Edge Extension IDs to `MILO_ALLOWED_EXTENSION_IDS` in Render env vars.
