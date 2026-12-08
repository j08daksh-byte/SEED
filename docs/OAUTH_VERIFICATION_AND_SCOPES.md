# MILO Mail — Production Google OAuth 2.0 Verification & Scope Justification

> **Status Note:** MILO's OAuth client code, encrypted per-user token storage (`gmail_token.enc`), Limited-Use compliance gate, and public web endpoints (`/`, `/privacy`, `/terms`) are implemented in code. **Google OAuth verification is NOT yet approved or submitted**; founder credentials, domain ownership verification, and CASA review are required before removing the "Testing" user cap.

---

## 1. Exact Production OAuth Consent Screen Configuration

Replace `<your-domain>` with your deployed HTTPS backend or custom domain (for example `milo-companion-api.onrender.com`):

| Google Cloud Field | Exact Production Value | Verified Behavior in Repo |
|---|---|---|
| **App Name** | `MILO Browser Companion` | Shown on consent screen & landing page (`GET /`) |
| **User Support Email** | Founder support email (set `MILO_SUPPORT_EMAIL`) | Matches contact shown on `GET /privacy` |
| **App Homepage** | `https://<your-domain>/` | Served publicly without login via [public_pages.py](file:///C:/Users/j08da/OneDrive/Desktop/Seed/backend/web/public_pages.py) |
| **Privacy Policy Link** | `https://<your-domain>/privacy` | Same origin as homepage; public without login; matches actual code behavior |
| **Terms of Service Link** | `https://<your-domain>/terms` | Same origin as homepage; public without login |
| **Authorized Domains** | `<your-domain>` (e.g. `onrender.com` or custom root domain) | Verify via Google Search Console DNS TXT or `MILO_SITE_VERIFICATION_TOKEN` meta tag |
| **Authorized Redirect URI** | `https://<your-domain>/api/v1/gmail/oauth/callback` | Matches `GOOGLE_REDIRECT_URI` & [`handle_oauth_callback`](file:///C:/Users/j08da/OneDrive/Desktop/Seed/backend/main.py) |

> **Domain Verification Tip:** If using a shared platform subdomain (like `.onrender.com`), using your own custom domain on Render allows full **Google Search Console DNS TXT verification**, which Google OAuth verification requires for Authorized Domains. Alternatively, set `MILO_SITE_VERIFICATION_TOKEN` in Render env vars to inject the `<meta name="google-site-verification" ...>` tag into `GET /`.

---

## 2. Scope Selection & Minimum Privilege Justification

MILO requests **one single Gmail OAuth scope**:

- `https://www.googleapis.com/auth/gmail.modify` **(Restricted Scope)**

### Why `gmail.modify` instead of broader or split scopes?
1. **Why NOT `https://mail.google.com/`?** MILO never permanently deletes mail batches or accesses full IMAP/POP admin actions, so requesting `https://mail.google.com/` would over-privilege.
2. **Why `gmail.modify` instead of `gmail.readonly` + `gmail.send`?**
   - MILO provides four unified mailbox actions requested directly by the user:
     1. Searching/reading threads (`gmail_search`, `gmail_read_thread`)
     2. Creating and updating reviewable Gmail drafts (`gmail_create_draft`, `update_draft`)
     3. Sending user-confirmed replies on editable cards (`gmail_propose_send` -> `/api/v1/actions/{id}/confirm`)
     4. Triaging inbox labels: archiving (`remove INBOX`), starring (`STARRED`), or marking read/unread (`gmail_modify_labels`)
   - `gmail.modify` covers all four workflows cleanly without requesting `https://mail.google.com/` or multiple overlapping scopes.
   - *(Note: If you later deploy an enterprise SKU that removes label triage + sending, `gmail.compose` or `gmail.readonly` reduces scope.)*

---

## 3. Google API Limited-Use & CASA Tier Requirements

Because `https://www.googleapis.com/auth/gmail.modify` is classified as a **Restricted Scope** and MILO runs a FastAPI backend that stores encrypted tokens and proxies authenticated Gmail API requests:

1. **Google API Services User Data Policy (Limited Use)**:
   - Enforce `MILO_PROVIDER_NO_TRAINING_CONFIRMED=true` in production **only after** confirming zero-retention / no-training API terms with your LLM provider (or run local Ollama). Without it, [verify_provider_mailbox_compliance](file:///C:/Users/j08da/OneDrive/Desktop/Seed/backend/ai/registry.py) fails closed and blocks sending restricted Gmail data to external models.
   - OAuth tokens are stored encrypted per user (`data/tokens/<uid>/gmail_token.enc`) with PBKDF2/Fernet key derivation from `MILO_SESSION_SECRET` and deleted immediately on `/api/v1/gmail/disconnect` or `DELETE /api/v1/account`.
2. **Cloud Application Security Assessment (CASA)**:
   - Public external verification of a restricted Gmail scope with cloud server token storage triggers an annual **CASA Tier 2 / AL2** security assessment via a Google-authorized App Defense Alliance (ADA) lab before public rollout beyond 100 test users.
   - Until Google verification + CASA is complete, keep the OAuth consent screen in **Testing** mode with approved test Gmail accounts added in Google Cloud Console.

---

## 4. Required Google Verification Demo Video Checklist (English)

When submitting for Google OAuth verification, record an unedited English screencast showing:
1. Browser address bar displaying the exact `client_id` parameter in the Google OAuth consent URL during `Settings → Connect Gmail`.
2. Google consent screen listing `MILO Browser Companion`, `https://www.googleapis.com/auth/gmail.modify`, and links matching `https://<your-domain>/privacy` and `/terms`.
3. Granting consent and returning cleanly to `/api/v1/gmail/oauth/callback`.
4. Demonstrating end-to-end user-initiated value inside the MILO side panel: summarizing an email thread, editing a confirmation card, verifying SHA-256 send receipt / draft creation, and disconnecting/revoking access cleanly (`Disconnect` & `Delete Account`).
