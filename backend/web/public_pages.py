"""Public HTML pages for Google OAuth verification, Chrome/Edge Store listings, and end users."""

from __future__ import annotations

import html
import os


def _layout(title: str, description: str, body_html: str, public_base_url: str, extra_head: str = "") -> str:
    safe_base = html.escape(public_base_url.rstrip("/"))
    safe_title = html.escape(title)
    safe_desc = html.escape(description)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <meta name="description" content="{safe_desc}" />
  {extra_head}
  <style>
    :root {{
      --bg: #080d14;
      --surface: #0f1722;
      --surface-2: #152130;
      --border: rgba(148, 163, 184, 0.18);
      --teal: #14b8a6;
      --teal-bright: #2dd4bf;
      --text: #eef2f7;
      --muted: #94a3b8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Inter, Roboto, sans-serif;
      background: radial-gradient(circle at top right, rgba(20, 184, 166, 0.12), transparent 42%), var(--bg);
      color: var(--text);
      line-height: 1.65;
    }}
    a {{ color: var(--teal-bright); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .wrap {{ max-width: 980px; margin: 0 auto; padding: 24px 20px 64px; }}
    header {{
      display: flex; align-items: center; justify-content: space-between;
      flex-wrap: wrap; gap: 14px; padding-bottom: 20px; border-bottom: 1px solid var(--border);
    }}
    .brand {{ font-weight: 800; font-size: 18px; letter-spacing: 0.04em; display: flex; align-items: center; gap: 10px; }}
    .orb {{ width: 12px; height: 12px; border-radius: 50%; background: var(--teal-bright); box-shadow: 0 0 12px var(--teal); }}
    nav {{ display: flex; gap: 18px; font-size: 14px; }}
    .hero {{ padding: 48px 0 32px; }}
    .badge {{
      display: inline-block; padding: 4px 10px; border-radius: 99px;
      background: rgba(20, 184, 166, 0.14); border: 1px solid rgba(45, 212, 191, 0.35);
      color: var(--teal-bright); font-size: 12px; font-weight: 700; letter-spacing: 0.06em;
    }}
    h1 {{ font-size: clamp(28px, 4vw, 42px); line-height: 1.18; margin: 14px 0; }}
    h2 {{ font-size: 22px; margin: 28px 0 12px; color: #f8fafc; }}
    h3 {{ font-size: 16px; margin: 0 0 8px; color: var(--teal-bright); }}
    p.lead {{ font-size: 17px; color: var(--muted); max-width: 760px; }}
    .grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 16px; margin: 24px 0;
    }}
    .card {{
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 14px; padding: 18px;
    }}
    .card p, .prose p, .prose li {{ color: var(--muted); font-size: 14.5px; }}
    .cta-row {{ display: flex; gap: 12px; flex-wrap: wrap; margin-top: 22px; }}
    .btn-primary {{
      background: var(--teal); color: #042f2e; font-weight: 700;
      padding: 10px 18px; border-radius: 10px; font-size: 14px;
    }}
    .btn-secondary {{
      border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
      padding: 10px 18px; border-radius: 10px; font-size: 14px; font-weight: 600;
    }}
    .prose {{
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 16px; padding: 28px; margin-top: 28px;
    }}
    code {{
      font-family: Consolas, monospace; background: var(--surface-2);
      padding: 2px 6px; border-radius: 5px; font-size: 13px; color: #e2e8f0;
    }}
    footer {{
      margin-top: 48px; padding-top: 20px; border-top: 1px solid var(--border);
      display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px;
      color: var(--muted); font-size: 13px;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div class="brand"><span class="orb"></span> MILO Companion</div>
      <nav>
        <a href="{safe_base}/">Home</a>
        <a href="{safe_base}/privacy">Privacy Policy</a>
        <a href="{safe_base}/terms">Terms of Service</a>
        <a href="{safe_base}/health">Service Status</a>
      </nav>
    </header>
    {body_html}
    <footer>
      <span>MILO — Grounded Multilingual AI Browser Companion</span>
      <span>
        <a href="{safe_base}/">Homepage</a> ·
        <a href="{safe_base}/privacy">Privacy Policy</a> ·
        <a href="{safe_base}/terms">Terms of Service</a>
      </span>
    </footer>
  </div>
</body>
</html>"""


def render_landing_page(public_base_url: str) -> str:
    safe_base = html.escape(public_base_url.rstrip("/"))
    verify_token = os.getenv("MILO_SITE_VERIFICATION_TOKEN", "").strip()
    extra_meta = (
        f'<meta name="google-site-verification" content="{html.escape(verify_token)}" />'
        if verify_token
        else ""
    )
    body = f"""
    <section class="hero">
      <span class="badge">MANIFEST V3 CHROME &amp; EDGE COMPANION</span>
      <h1>Your grounded multilingual browser companion for research, documents, and Gmail workflows.</h1>
      <p class="lead">
        MILO combines a persistent Chrome &amp; Edge Manifest V3 side panel with isolated per-user workspaces,
        official Gmail OAuth 2.0 integration, explicit Page Lens DOM capture, and human-confirmed actions.
      </p>
      <div class="cta-row">
        <a class="btn-primary" href="{safe_base}/privacy">Read Privacy Policy</a>
        <a class="btn-secondary" href="{safe_base}/terms">Terms of Service</a>
        <a class="btn-secondary" href="https://github.com/j08daksh-byte/SEED" target="_blank" rel="noopener noreferrer">Source &amp; Documentation</a>
      </div>
    </section>

    <h2>Core Capabilities</h2>
    <div class="grid">
      <div class="card">
        <h3>MILO Lens (Explicit Tab Context)</h3>
        <p>Reads visible page text cleanly using Mozilla Readability only when you click Capture Page or enable Use Lens — never passive background history tracking.</p>
      </div>
      <div class="card">
        <h3>MILO Mail (Official Gmail OAuth 2.0)</h3>
        <p>Connects via Google OAuth 2.0 using minimum <code>gmail.modify</code> permissions with Fernet-encrypted per-user storage and editable confirmation cards with SHA-256 receipts.</p>
      </div>
      <div class="card">
        <h3>Documents, Calendar &amp; Planning</h3>
        <p>Extracts PDFs, CSVs, and resumes, generates Markdown/PDF briefing reports, prepares <code>.ics</code> invites, and organizes P0–P3 daily execution plans per user.</p>
      </div>
      <div class="card">
        <h3>Multilingual &amp; Grounded Navigation</h3>
        <p>Understands English, Hindi, and Hinglish naturally while enforcing bounded read-only search, CAPTCHA non-bypass, and verifiable clickable sources.</p>
      </div>
    </div>

    <div class="prose">
      <h2>Google API Limited-Use &amp; Security Architecture</h2>
      <ul>
        <li><strong>Per-User Isolation:</strong> Every account uses scrypt password hashing, signed Bearer JWT sessions with revocation (<code>/api/v1/auth/logout</code>), and per-user data scoping across conversations, tasks, exports, memory, and encrypted OAuth tokens.</li>
        <li><strong>Explicit Human Confirmation:</strong> External actions such as sending Gmail replies or filling web forms pause on an editable review card before execution.</li>
        <li><strong>Google API User Data Policy:</strong> Access and transfer of information received from Google APIs adheres strictly to the <a href="https://developers.google.com/terms/api-services-user-data-policy" target="_blank" rel="noopener noreferrer">Google API Services User Data Policy</a>, including the Limited Use requirements. Live mailbox content is blocked from external AI providers unless zero-retention/no-training compliance (<code>MILO_PROVIDER_NO_TRAINING_CONFIRMED=true</code>) or local inference is active.</li>
        <li><strong>Self-Service Deletion:</strong> Users can disconnect Gmail or permanently delete their account and all stored artifacts directly inside Extension Settings (<code>DELETE /api/v1/account</code>).</li>
      </ul>
    </div>
    """
    return _layout(
        title="MILO — AI Browser Companion",
        description="Official landing page for MILO AI Browser Companion (Manifest V3 Extension & FastAPI Backend).",
        body_html=body,
        public_base_url=public_base_url,
        extra_head=extra_meta,
    )


def render_privacy_policy(public_base_url: str) -> str:
    safe_base = html.escape(public_base_url.rstrip("/"))
    contact_email = html.escape(os.getenv("MILO_SUPPORT_EMAIL", "j08daksh@gmail.com"))
    body = f"""
    <section class="prose">
      <span class="badge">PRIVACY POLICY</span>
      <h1>MILO Privacy Policy</h1>
      <p><strong>Effective Date:</strong> December 2026 &nbsp;|&nbsp; <strong>Service URL:</strong> <code>{safe_base}</code> &nbsp;|&nbsp; <strong>Support:</strong> <code>{contact_email}</code></p>

      <h2>1. Data We Access and Collect</h2>
      <ul>
        <li><strong>Account Credentials:</strong> Email address and scrypt-salted password hash used solely to isolate your personal workspace and authenticate API requests via signed HS256 JWT tokens.</li>
        <li><strong>Active Tab Context (Explicit Capture Only):</strong> When you click <em>Capture Page</em> or enable <em>Use Lens</em>, MILO reads the visible DOM text, URL, title, and non-password form labels of your active browser tab. MILO does <strong>not</strong> track passive browsing history or background tabs.</li>
        <li><strong>Optional Tab Screenshots:</strong> Screenshots are captured via Chrome/Edge <code>activeTab</code> only when you click <em>Shot</em>, and image data is forwarded only when an active vision-capable model is configured.</li>
        <li><strong>Uploaded Files &amp; Notes:</strong> PDFs, CSVs, text files, and memory snippets you explicitly attach or save are extracted cleanly and scoped per user.</li>
        <li><strong>Optional Gmail Data (OAuth 2.0):</strong> When you connect Gmail via official OAuth (<code>https://www.googleapis.com/auth/gmail.modify</code>), MILO accesses mailbox messages, threads, drafts, and labels strictly to fulfill your explicit inbox research, triage, labeling, and human-confirmed reply requests.</li>
      </ul>

      <h2>2. How Data Is Stored and Protected</h2>
      <ul>
        <li><strong>Encrypted OAuth Tokens:</strong> Per-user Gmail OAuth tokens are encrypted at rest with Fernet symmetric encryption derived from the server secret (<code>gmail_token.enc</code>) and deleted immediately upon disconnect or account deletion.</li>
        <li><strong>Cross-User Isolation:</strong> Database tables (conversations, pending confirmation actions, tasks, reminders, settings, quotas), FTS5 search indexes, and exported PDF/Markdown/<code>.ics</code> files are isolated per <code>user_id</code>.</li>
        <li><strong>Secret Redaction:</strong> Automated secret scanning redacts API keys and bearer tokens before long-term contextual memory storage.</li>
        <li><strong>Zero Remote Code:</strong> The Manifest V3 extension ships all executable UI/background logic locally in the verified store package and performs no dynamic remote script evaluation.</li>
      </ul>

      <h2>3. Third-Party AI Providers &amp; Google API Limited Use</h2>
      <p>
        User prompts, attached documents, and explicitly consented context are sent over HTTPS TLS to your configured AI inference provider (such as Groq or local Ollama). Live Gmail content is blocked by default (<code>MILO_PROVIDER_NO_TRAINING_CONFIRMED</code>) unless the provider operates under verified zero-retention / no-training terms or local loopback inference.
      </p>
      <p>
        <strong>Google API Limited Use Disclosure:</strong> MILO's use and transfer to any other app of information received from Google APIs strictly adheres to the
        <a href="https://developers.google.com/terms/api-services-user-data-policy" target="_blank" rel="noopener noreferrer">Google API Services User Data Policy</a>,
        including the Limited Use requirements. MILO never sells Google user data, never uses mailbox data for advertising, never trains generalized AI/ML models on Gmail data, and prohibits unauthorized human inspection of mailbox contents.
      </p>

      <h2>4. User Controls, Retention &amp; Deletion</h2>
      <ul>
        <li><strong>Sign Out &amp; Token Revocation:</strong> Clicking <em>Sign Out</em> (<code>POST /api/v1/auth/logout</code>) immediately revokes your active JWT token ID (<code>jti</code>).</li>
        <li><strong>Disconnect Gmail:</strong> Clicking <em>Disconnect</em> revokes Gmail consent flags and permanently removes your encrypted OAuth token file.</li>
        <li><strong>Permanent Account Deletion:</strong> Clicking <em>Delete Account</em> inside Extension Settings (<code>DELETE /api/v1/account</code>) immediately disconnects Gmail, purges your conversations, action cards, tasks, reminders, FTS5 memory, exported files, and user record. You can also contact <code>{contact_email}</code> for support inquiries.</li>
      </ul>
    </section>
    """
    return _layout(
        title="Privacy Policy — MILO AI Browser Companion",
        description="Accurate data handling, Google API Limited Use disclosure, storage encryption, and deletion policy for MILO.",
        body_html=body,
        public_base_url=public_base_url,
    )


def render_terms_of_service(public_base_url: str) -> str:
    safe_base = html.escape(public_base_url.rstrip("/"))
    body = f"""
    <section class="prose">
      <span class="badge">TERMS OF SERVICE</span>
      <h1>MILO Terms of Service</h1>
      <p><strong>Effective Date:</strong> December 2026 &nbsp;|&nbsp; <strong>Service URL:</strong> <code>{safe_base}</code></p>

      <h2>1. Acceptance &amp; Purpose</h2>
      <p>
        By installing the MILO Browser Companion extension or accessing <code>{safe_base}</code>, you agree to these Terms.
        MILO is an AI-assisted productivity, browser research, document, and optional Gmail workflow companion.
      </p>

      <h2>2. Human-in-the-Loop Responsibility</h2>
      <ul>
        <li><strong>Review Before Action:</strong> AI outputs may contain mistakes. You are solely responsible for reviewing and editing email recipients, subjects, bodies, calendar invites, and form fields inside MILO confirmation cards prior to clicking <em>Confirm &amp; Send</em> or approving submission.</li>
        <li><strong>Authorized Accounts Only:</strong> You may only connect Gmail accounts and browse sites you are authorized to access.</li>
      </ul>

      <h2>3. Acceptable Use &amp; Safety Boundaries</h2>
      <ul>
        <li>You must not use MILO to send unsolicited spam, bypass CAPTCHAs or anti-bot protections, circumvent authentication/access controls, scrape restricted non-public endpoints, or violate applicable law.</li>
        <li>Fair-use rate limiting (<code>HTTP 429</code>) and per-user/global AI quotas apply to protect service availability.</li>
      </ul>

      <h2>4. Service Availability &amp; Warranty Disclaimer</h2>
      <p>
        MILO is provided on an &ldquo;AS IS&rdquo; and &ldquo;AS AVAILABLE&rdquo; basis without warranties of merchantability, fitness for a particular purpose, or uninterrupted uptime, particularly when deployed on free-tier cloud infrastructure or third-party AI APIs.
      </p>

      <h2>5. Account Termination &amp; Data Deletion</h2>
      <p>
        You may terminate usage at any time by uninstalling the extension and using <em>Delete Account</em> in Extension Settings (<code>DELETE /api/v1/account</code>). Operators may suspend abusive accounts exceeding rate or policy limits.
      </p>
    </section>
    """
    return _layout(
        title="Terms of Service — MILO AI Browser Companion",
        description="Terms of Service for MILO AI Browser Companion.",
        body_html=body,
        public_base_url=public_base_url,
    )
