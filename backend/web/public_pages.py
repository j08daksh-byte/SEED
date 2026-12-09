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
      --bg: #07090a;
      --surface: #0f1417;
      --surface-2: #151c20;
      --border: rgba(226, 232, 240, 0.09);
      --teal: #059669;
      --teal-bright: #10b981;
      --brass: #c8a96e;
      --text: #eceff2;
      --muted: #8b96a3;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
      background:
        radial-gradient(ellipse 65% 45% at 85% -10%, rgba(16, 185, 129, 0.07), transparent),
        var(--bg);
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
    .brand {{ font-weight: 700; font-size: 16px; letter-spacing: 0.08em; display: flex; align-items: center; gap: 10px; }}
    .orb {{ width: 9px; height: 9px; border-radius: 2px; transform: rotate(45deg); background: var(--teal-bright); box-shadow: 0 0 8px rgba(16, 185, 129, 0.55); }}
    nav {{ display: flex; gap: 18px; font-size: 13.5px; }}
    .hero {{ padding: 48px 0 32px; }}
    .badge {{
      display: inline-block; padding: 4px 10px; border-radius: 4px;
      background: rgba(200, 169, 110, 0.11); border: 1px solid rgba(200, 169, 110, 0.35);
      color: var(--brass); font-size: 11px; font-weight: 700; letter-spacing: 0.09em;
    }}
    h1 {{ font-size: clamp(28px, 4vw, 40px); line-height: 1.18; margin: 14px 0; letter-spacing: -0.025em; }}
    h2 {{ font-size: 20px; margin: 28px 0 12px; color: #f8fafc; }}
    h3 {{ font-size: 15px; margin: 0 0 8px; color: var(--brass); }}
    p.lead {{ font-size: 16px; color: var(--muted); max-width: 760px; }}
    .grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 16px; margin: 24px 0;
    }}
    .card {{
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 6px; padding: 18px;
    }}
    .card p, .prose p, .prose li {{ color: var(--muted); font-size: 14.5px; }}
    .cta-row {{ display: flex; gap: 12px; flex-wrap: wrap; margin-top: 22px; }}
    .btn-primary {{
      background: var(--teal); color: #f8fafc; font-weight: 600;
      padding: 10px 18px; border-radius: 5px; font-size: 13.5px;
    }}
    .btn-secondary {{
      border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
      padding: 10px 18px; border-radius: 5px; font-size: 13.5px; font-weight: 600;
    }}
    .prose {{
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 6px; padding: 28px; margin-top: 28px;
    }}
    code {{
      font-family: Consolas, monospace; background: var(--surface-2);
      padding: 2px 6px; border-radius: 4px; font-size: 13px; color: #e2e8f0;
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
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>MILO — Sovereign AI Browser Companion</title>
  <meta name="description" content="Grounded multilingual browser companion with live extension tab sync, Gmail OAuth 2.0 workflows, document intelligence, and human-confirmed actions." />
  {extra_meta}
  <link rel="stylesheet" href="/web-assets/workspace.css" />
</head>
<body>
  <div class="sov-shell">
    <header class="sov-topbar">
      <div style="display:flex;align-items:center;gap:12px;">
        <button id="btnToggleRail" class="icon-btn" title="Toggle Sidebar" aria-label="Toggle Sidebar">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
        </button>
        <div class="sov-brand">
          <div class="sov-sigil" aria-hidden="true"><span class="sov-sigil-core"></span></div>
          <span>MILO</span>
        </div>
      </div>

      <nav class="sov-tabs" aria-label="Primary Views">
        <button id="tabWorkspace" class="sov-tab active" type="button">Workspace</button>
        <button id="tabSpec" class="sov-tab" type="button">Architecture &amp; Spec</button>
        <a class="sov-tab" href="{safe_base}/privacy">Privacy</a>
        <a class="sov-tab" href="{safe_base}/terms">Terms</a>
      </nav>

      <div class="sov-top-right">
        <button id="btnStatusChip" class="status-chip" type="button" title="Connection &amp; Auth">
          <span id="statusDot" class="dot"></span>
          <span id="statusLabel">Connecting</span>
        </button>
        <button id="btnOpenSettings" class="icon-btn" title="Workspace Settings" aria-label="Settings">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1.02 1.41 1.11H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
        </button>
      </div>
    </header>

    <!-- View 1: Interactive Sovereign Web Workspace -->
    <section id="viewWorkspace" class="workspace-view">
      <aside id="rail" class="rail">
        <button id="btnNewThread" class="rail-new-btn" type="button">+ New Thread</button>

        <div>
          <p class="rail-section-label">Extension Tab Sync</p>
          <div class="sync-card">
            <div id="syncTitle" class="sync-title">No tab synced yet</div>
            <div id="syncUrl" class="sync-url">Click + Page in Edge/Chrome or fetch a URL</div>
            <div style="display:flex;gap:6px;">
              <button id="btnTogglePageAttach" class="btn-sov-ghost" style="flex:1;padding:4px 8px;font-size:11.5px;" disabled>Attach</button>
              <button id="btnRefreshSync" class="btn-sov-ghost" style="padding:4px 8px;font-size:11.5px;" title="Pull latest synced tab">↻ Sync</button>
            </div>
            <div class="url-fetch-row">
              <input id="inpPublicUrl" class="sov-input" type="url" placeholder="https://... attach webpage" style="font-size:11.5px;padding:5px 7px;" />
              <button id="btnFetchUrl" class="btn-sov-primary" style="padding:5px 9px;font-size:11.5px;">Fetch</button>
            </div>
          </div>
        </div>

        <div>
          <p class="rail-section-label">Quick Workflows</p>
          <div class="quick-list">
            <button class="rail-action" data-prompt="Check my important emails, deadlines, and draft replies for my confirmation."><span>Inbox &amp; Deadlines</span><span class="rail-action-tag">MAIL</span></button>
            <button class="rail-action" data-prompt="Amazon par ₹1500 ke andar best power bank find karo."><span>Budget Research</span><span class="rail-action-tag">NAV</span></button>
            <button class="rail-action" data-prompt="Build my prioritized P0-P3 daily plan from saved tasks and schedule."><span>Daily Execution Plan</span><span class="rail-action-tag">PLAN</span></button>
            <button class="rail-action" data-action="upload"><span>Analyze Resume / PDF</span><span class="rail-action-tag">DOC</span></button>
          </div>
        </div>

        <div style="flex:1;display:flex;flex-direction:column;min-height:0;">
          <p class="rail-section-label">Recent Threads</p>
          <div id="historyList" class="history-scroll"></div>
        </div>

        <div class="rail-footer">
          <div id="railGmailLabel">Mail: —</div>
          <div id="quotaLabel">Daily usage: —</div>
          <div class="quota-bar-bg"><div id="quotaBarFill" class="quota-bar-fill"></div></div>
        </div>
      </aside>

      <main class="stage">
        <div id="stageBanner" class="stage-banner hidden">
          <span id="stageBannerText">Unlock workspace to begin.</span>
          <button id="btnBannerUnlock" class="btn-sov-primary" type="button">Unlock / Sign In</button>
        </div>

        <div id="chatScroll" class="chat-scroll">
          <div id="chatColumn" class="chat-column">
            <div id="emptyHero" class="empty-hero">
              <div class="empty-kicker">SOVEREIGN BROWSER COMPANION</div>
              <h1>Focused execution across your tabs, inbox, and research.</h1>
              <p>
                Ask in English, Hindi, or Hinglish. Sync your active Edge/Chrome tab seamlessly, analyze PDFs &amp; job listings, compare products within budget, or triage Gmail with explicit human approval.
              </p>
              <div class="starter-grid">
                <button class="starter-card" data-prompt="Check my important emails, deadlines, and draft replies for my confirmation.">
                  <span class="starter-tag">MILO MAIL</span>
                  <span class="starter-title">Inbox Triage &amp; Reply Drafts</span>
                  <span class="starter-desc">Surface urgent threads, deadlines, and prepare editable replies.</span>
                </button>
                <button class="starter-card" data-sync="true" data-prompt="Summarize the synced webpage, list verified facts vs recommendations, and suggest next steps.">
                  <span class="starter-tag">PAGE LENS</span>
                  <span class="starter-title">Analyze Synced Browser Tab</span>
                  <span class="starter-desc">Ground answers directly in your latest Edge capture or fetched URL.</span>
                </button>
                <button class="starter-card" data-prompt="Amazon par ₹1500 ke andar best power bank find karo.">
                  <span class="starter-tag">NAVIGATOR</span>
                  <span class="starter-title">Guided Shopping &amp; Comparison</span>
                  <span class="starter-desc">Parse budget intent, inspect live listings, and compare trade-offs.</span>
                </button>
                <button class="starter-card" data-prompt="Build my prioritized P0-P3 daily plan from saved tasks and schedule.">
                  <span class="starter-tag">EXECUTION</span>
                  <span class="starter-title">Prioritized Daily Schedule</span>
                  <span class="starter-desc">Organize tasks and generate calendar-ready blocks &amp; briefings.</span>
                </button>
              </div>
            </div>
          </div>
        </div>

        <footer class="composer-dock">
          <div class="composer-inner">
            <div id="suggestRow" class="suggest-row hidden"></div>
            <div id="attachRow" class="attach-row hidden"></div>
            <div class="composer-box">
              <textarea id="chatInput" rows="1" placeholder="Command MILO (English, Hindi, or Hinglish)..." aria-label="Command MILO"></textarea>
              <div class="composer-controls">
                <div style="display:flex;align-items:center;gap:8px;">
                  <select id="langSelect" class="sov-select" title="Response Language">
                    <option value="auto">Auto</option>
                    <option value="en">EN</option>
                    <option value="hinglish">Hinglish</option>
                    <option value="hi">हिंदी</option>
                  </select>
                  <input id="inpFileUpload" type="file" class="hidden" accept=".pdf,.csv,.txt,.md,.json,.py,.js,.png,.jpg,.jpeg,.webp" />
                  <button id="btnAttachFile" class="icon-btn" title="Attach PDF, Resume, CSV, or Code" aria-label="Attach file">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
                  </button>
                  <button id="btnVoice" class="icon-btn" title="Voice Dictation" aria-label="Voice input">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
                  </button>
                </div>
                <div style="display:flex;align-items:center;gap:8px;">
                  <button id="btnStop" class="btn-sov-ghost hidden" style="color:var(--red);border-color:rgba(248,113,113,0.4);">Stop</button>
                  <button id="btnSend" class="btn-sov-primary">Execute</button>
                </div>
              </div>
            </div>
          </div>
        </footer>
      </main>
    </section>

    <!-- View 2: Architecture, Capabilities & Google API Policy Spec -->
    <section id="viewSpec" class="spec-view hidden">
      <div class="spec-wrap">
        <div class="spec-hero">
          <span style="display:inline-block;padding:4px 10px;border-radius:4px;border:1px solid rgba(200,169,110,0.35);background:rgba(200,169,110,0.1);color:var(--brass);font-size:11px;font-weight:700;letter-spacing:0.09em;">MANIFEST V3 + UNIFIED WEB ARCHITECTURE</span>
          <h1>Grounded autonomy with deterministic speed and explicit human control.</h1>
          <p class="muted" style="font-size:16px;max-width:740px;">
            MILO pairs a lightweight Manifest V3 Edge/Chrome side panel with this full-screen Sovereign Web Workspace over a local-first FastAPI &amp; SQLite runtime — sharing live tab captures, encrypted Gmail OAuth 2.0 sessions, and zero-token deterministic execution paths.
          </p>
          <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:20px;">
            <a class="btn-sov-primary" href="{safe_base}/privacy">Privacy Policy</a>
            <a class="btn-sov-ghost" href="{safe_base}/terms">Terms of Service</a>
            <a class="btn-sov-ghost" href="https://github.com/j08daksh-byte/SEED" target="_blank" rel="noopener noreferrer">GitHub Repository</a>
          </div>
        </div>

        <div class="spec-grid">
          <div class="spec-card">
            <h3>1. Extension ↔ Web Sync</h3>
            <p>Explicitly captured active tabs (+ Page via Mozilla Readability) sync directly to this workspace so you can inspect LinkedIn jobs or Amazon listings across either surface.</p>
          </div>
          <div class="spec-card">
            <h3>2. MILO Mail (OAuth 2.0)</h3>
            <p>Minimum <code>gmail.modify</code> scope with Fernet per-user encryption, local privacy separation, editable confirmation cards, duplicate-send protection, and SHA-256 receipts.</p>
          </div>
          <div class="spec-card">
            <h3>3. Bounded Web Navigator</h3>
            <p>Parses natural Hindi/Hinglish/English budget constraints, prepares clean merchant searches, extracts visible DOM listings without CAPTCHA bypass, and builds grounded comparisons.</p>
          </div>
          <div class="spec-card">
            <h3>4. Zero-Token Fast Paths</h3>
            <p>Greetings, search link preparation, inbox listings, task capture, calendar reminders, and daily P0–P3 schedules execute deterministically in ~15ms using zero LLM quota.</p>
          </div>
        </div>

        <div class="spec-card" style="padding:26px;">
          <h2 style="margin-top:0;">Google API Limited-Use &amp; Security Architecture</h2>
          <ul style="color:var(--muted);padding-left:20px;line-height:1.75;">
            <li><strong>Per-User Isolation:</strong> Every account uses scrypt password hashing, signed Bearer JWT sessions with revocation (<code>/api/v1/auth/logout</code>), and per-user data scoping across conversations, tasks, exports, memory, and encrypted OAuth tokens.</li>
            <li><strong>Explicit Human Confirmation:</strong> External actions such as sending Gmail replies or filling web forms pause on an editable review card before execution.</li>
            <li><strong>Google API User Data Policy:</strong> Access and transfer of information received from Google APIs adheres strictly to the <a href="https://developers.google.com/terms/api-services-user-data-policy" target="_blank" rel="noopener noreferrer">Google API Services User Data Policy</a>, including the Limited Use requirements. Live mailbox content is blocked from external AI providers unless zero-retention/no-training compliance (<code>MILO_PROVIDER_NO_TRAINING_CONFIRMED=true</code>) or local inference is active.</li>
            <li><strong>Self-Service Deletion:</strong> Users can disconnect Gmail or permanently delete their account and all stored artifacts directly via Settings (<code>DELETE /api/v1/account</code>).</li>
          </ul>
        </div>
      </div>
    </section>
  </div>

  <!-- Settings & Auth Modal -->
  <div id="modalSettings" class="modal-backdrop hidden" role="dialog" aria-modal="true" aria-label="Workspace Settings">
    <div class="modal-card">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:15px;">Workspace Configuration</h3>
        <button id="btnCloseSettings" class="icon-btn" aria-label="Close">✕</button>
      </div>

      <div id="localPairBox" class="modal-section">
        <h4>Local Backend Access</h4>
        <p id="setAuthNote" class="muted" style="margin:0;font-size:12px;">Enter the token from <code>backend/data/.milo_token</code> (or open via Extension ↗ button).</p>
        <div style="display:flex;gap:8px;">
          <input id="inpLocalToken" type="password" class="sov-input" placeholder="X-MILO-Token" />
          <button id="btnPairLocal" class="btn-sov-primary">Unlock</button>
        </div>
      </div>

      <div id="prodAuthBox" class="modal-section hidden">
        <h4>Account Session</h4>
        <input id="inpLoginEmail" type="email" class="sov-input" placeholder="Email" />
        <input id="inpLoginPass" type="password" class="sov-input" placeholder="Password" />
        <div style="display:flex;gap:8px;">
          <button id="btnSignIn" class="btn-sov-primary">Sign In</button>
          <button id="btnRegister" class="btn-sov-ghost">Register</button>
        </div>
      </div>

      <div class="modal-section">
        <h4>Model &amp; Provider</h4>
        <select id="selModel" class="sov-select" style="width:100%;padding:7px 9px;">
          <option value="openai/gpt-oss-120b">openai/gpt-oss-120b (Primary)</option>
          <option value="qwen/qwen3.8-27b">qwen/qwen3.8-27b (Fast)</option>
          <option value="openai/gpt-oss-20b">openai/gpt-oss-20b (Compact)</option>
        </select>
      </div>

      <div class="modal-section">
        <h4>MILO Mail (Gmail OAuth 2.0)</h4>
        <p id="setGmailNote" class="muted" style="margin:0;font-size:12px;">Checking status...</p>
        <div style="display:flex;gap:8px;">
          <button id="btnGmailConnect" class="btn-sov-primary">Connect Gmail</button>
          <button id="btnGmailDisconnect" class="btn-sov-ghost hidden">Disconnect</button>
        </div>
        <label style="display:flex;align-items:center;gap:8px;font-size:12px;color:var(--text-muted);margin-top:4px;">
          <input type="checkbox" id="chkMailConsent" />
          <span>Allow live mailbox summaries with zero-retention AI provider</span>
        </label>
        <label style="display:flex;align-items:center;gap:8px;font-size:12px;color:var(--text-muted);">
          <input type="checkbox" id="chkDemoMode" />
          <span>Use Demo Inbox when Gmail is disconnected</span>
        </label>
      </div>
    </div>
  </div>

  <script src="/web-assets/workspace.js"></script>
</body>
</html>"""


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
