# Google Cloud Setup Instructions (MILO Mail OAuth 2.0)

MILO uses the **official Gmail API** via OAuth 2.0 with the minimum required scope (`https://www.googleapis.com/auth/gmail.modify`) and never asks for Gmail passwords.

> **Recommendation:** Use a dedicated authorized test Gmail account during hackathon testing.

## Step 1 — Create or Select a Google Cloud Project
1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (e.g. `MILO-Hackathon-Edition`).

## Step 2 — Enable the Gmail API
1. Go to **APIs & Services → Library**.
2. Search for **Gmail API** and click **Enable**.

## Step 3 — Configure OAuth Consent Screen
1. Go to **APIs & Services → OAuth consent screen**.
2. Choose **External** (for personal/test Gmail accounts) and click **Create**.
3. Fill in:
   - App name: `MILO Browser Companion`
   - User support email & developer contact: your email
4. Under **Scopes**, add:
   - `https://www.googleapis.com/auth/gmail.modify`
5. Under **Test users**, add your dedicated test Gmail address (required while app status is *Testing*).

## Step 4 — Create OAuth 2.0 Client Credentials
1. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**.
2. Application type: **Web application**.
3. Name: `MILO Local Backend`
4. **Authorized redirect URIs**: add exactly:
   `http://127.0.0.1:8788/api/v1/gmail/oauth/callback`
5. Click **Create**.

## Step 5 — Connect Credentials to MILO
Choose either option:
- **Option A (JSON file)**: Download the client JSON and save it to:
  `backend/data/credentials.json`
- **Option B (.env variables)**: Copy Client ID & Client Secret into `.env`:
  ```env
  GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
  GOOGLE_CLIENT_SECRET=your-client-secret
  GOOGLE_REDIRECT_URI=http://127.0.0.1:8788/api/v1/gmail/oauth/callback
  ```

## Step 6 — Authorize in MILO
1. Start MILO (`start_milo.bat`).
2. Open the MILO Chrome Side Panel → **Settings (⚙)** → **Connect Gmail**.
3. Approve access for your test mailbox in Google's consent screen.
4. Enable **Allow MILO to send live mailbox content to the configured AI provider** when ready.
