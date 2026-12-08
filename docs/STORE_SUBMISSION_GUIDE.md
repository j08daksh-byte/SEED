# MILO — Chrome Web Store & Microsoft Edge Add-ons Submission Preparation

> **Status Note:** Packaging automation and MV3 compliance checks are implemented. **Store accounts have NOT been created, fees have NOT been paid, and packages have NOT been uploaded.**

---

## 1. Build Release ZIP Archives

Run after your HTTPS production backend is live:

```powershell
python scripts/build_extension.py --env production --api-url https://<your-domain> --homepage-url https://<your-domain>/ --target all
```

Generated artifacts under `dist/`:
- `dist/milo-chrome-mv3-prod.zip` — for Chrome Web Store Developer Dashboard
- `dist/milo-edge-mv3-prod.zip` — for Microsoft Edge Add-ons (Partner Center)

Built guarantees verified by automation:
- `config.js` sets `ENV: "production"` and points strictly to `https://<your-domain>`.
- `manifest.json` restricts `host_permissions` solely to `https://<your-domain>/*` (zero `127.0.0.1` / `localhost` references) and includes `homepage_url`.
- Zero remote executable scripts (`purify.min.js` bundled locally under `extension/vendor/`; MV3 CSP compliant).

---

## 2. Single Purpose Statement & Listing Copy

- **Product Name**: `MILO — AI Browser Companion`
- **Single Purpose Description**:
  > An authenticated browser side-panel AI companion that helps users analyze their explicitly captured active tab, extract attached documents, navigate supported search pages, and triage/draft user-confirmed Gmail workflows.
- **Homepage URL**: `https://<your-domain>/`
- **Privacy Policy URL**: `https://<your-domain>/privacy`
- **Support URL**: `https://github.com/j08daksh-byte/SEED/issues` (or `https://<your-domain>/`)

---

## 3. Exact Manifest V3 Permission Justifications

| Permission | Declared In | Reviewer Justification |
|---|---|---|
| `sidePanel` | `permissions` | Displays the persistent MILO companion interface alongside the user's browser tab without disrupting page layout. |
| `activeTab` | `permissions` | Grants temporary, user-invoked read access when the user clicks *Capture Page* or *Shot* (tab screenshot) on demand. |
| `tabs` | `permissions` | Detects tab switches to immediately clear or warn on stale captured page context, and opens user-approved Navigator research tabs. |
| `scripting` | `permissions` | Injects local Mozilla Readability extraction (`extension/vendor/`) solely inside the active tab upon explicit user action cleanly with zero remote code. |
| `storage` | `permissions` | Stores the user's own session Bearer token locally inside `chrome.storage.local`. |
| `https://*/*`, `http://*/*` | `optional_host_permissions` | Requested runtime-only via `chrome.permissions.request` when the user asks MILO to inspect or auto-fill a non-default origin after navigation. |
| `https://<your-domain>/*` | `host_permissions` | Allows the authenticated side panel to communicate over TLS with the user's MILO FastAPI backend. |

---

## 4. Chrome Web Store Privacy Practices Tab Disclosures

Match your dashboard answers strictly to [`public_pages.py`](file:///C:/Users/j08da/OneDrive/Desktop/Seed/backend/web/public_pages.py):
- **Personally Identifiable Information**: Yes (account email for authentication; optional connected Gmail messages handled strictly on user request).
- **Authentication Information**: Yes (JWT Bearer token stored in `chrome.storage.local` and optional user-approved Gmail OAuth token encrypted server-side).
- **Website Content**: Yes (explicitly captured active tab text/form labels only when clicking *Capture Page* / toggling *Use Lens*).
- **Web History / Location / Health / Financial**: **No** (MILO never tracks passive browsing history).
- **Limited Use Attestations**: Check all three Chrome Web Store Limited Use certifications (no sale of data, no unauthorized transfer/ads, human-reading restriction).

---

## 5. Chrome Web Store & Microsoft Edge Store Checklists

### Chrome Web Store
1. Register Chrome Web Store Developer account (one-time \$5 USD fee payable by founder).
2. Upload `dist/milo-chrome-mv3-prod.zip`.
3. Provide 1280x800 PNG screenshots of the side panel UI, Privacy Policy URL (`https://<your-domain>/privacy`), and permission justifications above.
4. Provide test user login credentials for store reviewers in the **Review Instructions** field so reviewers can test authenticated features without needing their own Gmail account (Demo Sandbox or reviewer test account).
5. Note the issued 32-character Extension ID and set `MILO_ALLOWED_EXTENSION_IDS` in Render to match it.

### Microsoft Edge Add-ons (Partner Center)
1. Sign in to Microsoft Partner Center (Edge Add-ons program requires **no registration fee**).
2. Upload `dist/milo-edge-mv3-prod.zip` (Edge natively supports Chromium MV3 `sidePanel` + `chrome.*` APIs used by MILO).
3. Set Privacy Policy URL (`https://<your-domain>/privacy`) matching Section 1.5.2 of Microsoft Edge Developer Policies (specific data collection, HTTPS transport, user deletion instructions).
4. Include reviewer test login credentials in **Notes for Certification** and add the issued Edge Extension ID to `MILO_ALLOWED_EXTENSION_IDS` (comma-separated: `<chrome_id>,<edge_id>`).
