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
  <title>MILO — Sovereign Companion</title>
  <meta name="description" content="Grounded multilingual browser companion with live extension tab sync, Gmail OAuth 2.0 workflows, document intelligence, and human-confirmed actions." />
  {extra_meta}
  <link rel="stylesheet" href="/web-assets/workspace.css" />
</head>
<body>
  <div id="doomShell" class="doom-shell">
    <!-- Atmospheric Doctor Doom Cathedral + Hooded Mask + Schematic Backdrop -->
    <div class="doom-sanctum-bg" aria-hidden="true">
      <svg viewBox="0 0 960 620" fill="none" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id="cathedralGlow" cx="50%" cy="42%" r="50%">
            <stop offset="0%" stop-color="#18b87a" stop-opacity="0.34"/>
            <stop offset="52%" stop-color="#0b3b28" stop-opacity="0.18"/>
            <stop offset="100%" stop-color="#040706" stop-opacity="0"/>
          </radialGradient>
          <linearGradient id="steelMask" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#475569" stop-opacity="0.45"/>
            <stop offset="50%" stop-color="#1e293b" stop-opacity="0.55"/>
            <stop offset="100%" stop-color="#0f172a" stop-opacity="0.35"/>
          </linearGradient>
          <linearGradient id="hoodGreen" x1="50%" y1="0%" x2="50%" y2="100%">
            <stop offset="0%" stop-color="#0e4a31" stop-opacity="0.48"/>
            <stop offset="100%" stop-color="#04120c" stop-opacity="0.1"/>
          </linearGradient>
        </defs>
        <!-- Cathedral vertical stained-glass lancets -->
        <ellipse cx="480" cy="275" rx="340" ry="260" fill="url(#cathedralGlow)"/>
        <g stroke="#18b87a" stroke-opacity="0.12" stroke-width="1">
          <path d="M180 60V560M230 30V580M290 20V590M360 15V600M600 15V600M670 20V590M730 30V580M780 60V560"/>
          <path d="M230 140C230 70 360 50 360 15M730 140C730 70 600 50 600 15"/>
          <circle cx="480" cy="285" r="245" stroke-dasharray="3 9" stroke="#c9a66b" stroke-opacity="0.16"/>
          <circle cx="480" cy="285" r="195" stroke-dasharray="14 6" stroke-opacity="0.18"/>
          <line x1="110" y1="285" x2="850" y2="285" stroke-opacity="0.08"/>
        </g>
        <!-- Hooded Sovereign Silhouette & Bevelled Iron Mask -->
        <path d="M480 58C388 58 318 148 302 272L284 468C342 520 408 552 480 552C552 552 618 520 676 468L658 272C642 148 572 58 480 58Z" fill="url(#hoodGreen)" stroke="rgba(24,184,122,0.18)" stroke-width="1.2"/>
        <path d="M480 118L406 146L390 228L404 338L446 392L480 402L514 392L556 338L570 228L554 146L480 118Z" fill="url(#steelMask)" stroke="rgba(201,166,107,0.22)" stroke-width="1.2"/>
        <!-- Mask Brow Ridge, Nasal Plate & Respirator Grilles -->
        <path d="M406 186L480 206L554 186" stroke="rgba(203,213,225,0.28)" stroke-width="1.4"/>
        <path d="M480 120V398" stroke="rgba(203,213,225,0.16)" stroke-width="1"/>
        <path d="M432 318L462 326M438 338L464 344M444 358L466 362M528 318L498 326M522 338L496 344M516 358L494 362" stroke="rgba(148,163,184,0.28)" stroke-width="1.6" stroke-linecap="round"/>
        <!-- Reactive Emerald Visor Eyes -->
        <path class="bg-eye" d="M420 222L464 234L452 246L418 234Z" fill="#18b87a"/>
        <path class="bg-eye" d="M540 222L496 234L508 246L542 234Z" fill="#18b87a"/>
        <!-- Twin Cloak Clasps -->
        <circle cx="352" cy="442" r="24" stroke="rgba(201,166,107,0.26)" stroke-width="1.4" fill="rgba(10,18,14,0.65)"/>
        <circle cx="608" cy="442" r="24" stroke="rgba(201,166,107,0.26)" stroke-width="1.4" fill="rgba(10,18,14,0.65)"/>
        <path d="M376 446C426 476 534 476 584 446" stroke="rgba(201,166,107,0.24)" stroke-width="2" stroke-dasharray="5 4"/>
      </svg>
    </div>

    <canvas id="doomFxCanvas" class="doom-fx-canvas"></canvas>

    <header class="doom-topbar">
      <div class="brand-group">
        <button id="btnToggleRail" class="icon-btn" title="Toggle Sidebar" aria-label="Toggle Sidebar">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="9" y1="3" x2="9" y2="21"/></svg>
        </button>
        <div class="doom-brand">
          <div class="doom-visor" aria-hidden="true">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none">
              <path d="M4 7L12 3L20 7V15L12 21L4 15V7Z" stroke="#c9a66b" stroke-width="1.6"/>
              <path d="M7.5 11L10.5 12L12 10.5L13.5 12L16.5 11" stroke="#18b87a" stroke-width="1.8" stroke-linecap="round"/>
            </svg>
          </div>
          <span>MILO</span>
        </div>
      </div>

      <nav class="doom-tabs" aria-label="Primary Views">
        <button id="tabWorkspace" class="doom-tab active" type="button">Workspace</button>
        <button id="tabPermissions" class="doom-tab" type="button">Permissions</button>
        <button id="tabSpec" class="doom-tab" type="button">Spec</button>
        <a class="doom-tab" href="{safe_base}/privacy">Privacy</a>
        <a class="doom-tab" href="{safe_base}/terms">Terms</a>
      </nav>

      <div class="topbar-right">
        <div id="acquiredPill" class="acquired-pill" title="Session Willpower &amp; Remaining Daily Token Allowance">
          <span>⟡ WILL</span>
          <span id="acquiredCount" class="acquired-num">1,000</span>
          <span id="acquiredLeft" class="acquired-left">160K left</span>
        </div>
        <button id="btnStatusChip" class="status-chip" type="button" title="Connection &amp; Auth">
          <span id="statusDot" class="dot"></span>
          <span id="statusLabel">Connecting</span>
        </button>
        <button id="btnOpenSettings" class="icon-btn" title="Settings" aria-label="Settings">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1.02 1.41 1.11H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
        </button>
      </div>
    </header>

    <!-- View 1: ChatGPT-Clean Sovereign Workspace (Sidebar closed by default) -->
    <section id="viewWorkspace" class="workspace-view">
      <aside id="rail" class="rail collapsed">
        <button id="btnNewThread" class="rail-new-btn" type="button">
          <span>+ New Thread</span>
          <span style="color:var(--brass);font-size:11px;">⌘</span>
        </button>

        <div class="sync-compact">
          <div class="sync-row-head">
            <span>◎ Tab Lens</span>
            <div style="display:flex;gap:4px;">
              <button id="btnTogglePageAttach" class="btn-doom-ghost" style="padding:2px 7px;font-size:10.5px;" disabled>Attach</button>
              <button id="btnRefreshSync" class="btn-doom-ghost" style="padding:2px 6px;font-size:10.5px;" title="Sync from Extension">↻</button>
            </div>
          </div>
          <div id="syncTitle" class="sync-title">No active tab synced</div>
          <div id="syncUrl" class="sync-title muted" style="font-size:10.5px;font-family:var(--font-mono);"></div>
          <div class="url-row">
            <input id="inpPublicUrl" class="doom-input" type="url" placeholder="https://..." />
            <button id="btnFetchUrl" class="btn-doom-primary" style="padding:5px 9px;font-size:11px;">Fetch</button>
          </div>
        </div>

        <div class="rail-label">Chronicle</div>
        <div id="historyList" class="history-scroll"></div>

        <div class="rail-foot" id="railGmailLabel">Mail: —</div>
      </aside>

      <main class="stage">
        <div id="stageBanner" class="stage-banner hidden">
          <span id="stageBannerText">Unlock workspace to begin.</span>
          <button id="btnBannerUnlock" class="btn-doom-primary" type="button">Unlock</button>
        </div>

        <div id="chatScroll" class="chat-scroll">
          <div id="chatColumn" class="chat-column">
            <div id="emptyHero" class="empty-hero">
              <div class="eclipse-emblem" aria-hidden="true">
                <!-- Outer Rotating Astrolabe & Segmented Eldritch Ring -->
                <svg class="eclipse-outer" viewBox="0 0 120 120" fill="none">
                  <circle cx="60" cy="60" r="56" stroke="rgba(201,166,107,0.42)" stroke-width="1" stroke-dasharray="3 3"/>
                  <circle cx="60" cy="60" r="50" stroke="#18b87a" stroke-width="1.3" stroke-dasharray="22 8 6 8"/>
                  <polygon points="60,2 63,9 57,9" fill="#c9a66b"/>
                  <polygon points="60,118 63,111 57,111" fill="#c9a66b"/>
                  <polygon points="2,60 9,63 9,57" fill="#c9a66b"/>
                  <polygon points="118,60 111,63 111,57" fill="#c9a66b"/>
                </svg>
                <!-- Middle Counter-Rotating Sorcerer-Supreme Octagram -->
                <svg class="eclipse-mid" viewBox="0 0 120 120" fill="none">
                  <circle cx="60" cy="60" r="41" stroke="rgba(24,184,122,0.5)" stroke-width="0.9" stroke-dasharray="10 4"/>
                  <rect x="30" y="30" width="60" height="60" stroke="rgba(24,184,122,0.65)" stroke-width="1"/>
                  <rect x="30" y="30" width="60" height="60" transform="rotate(45 60 60)" stroke="rgba(201,166,107,0.62)" stroke-width="1"/>
                </svg>
                <!-- Inner Dual Hexagram Seal -->
                <svg class="eclipse-inner" viewBox="0 0 120 120" fill="none">
                  <polygon points="60,24 91,78 29,78" stroke="#18b87a" stroke-width="1.15" stroke-opacity="0.72"/>
                  <polygon points="60,96 91,42 29,42" stroke="#c9a66b" stroke-width="1.15" stroke-opacity="0.65"/>
                </svg>
                <!-- Center Iron Mask Crest -->
                <div class="mandala-crest">
                  <svg width="26" height="26" viewBox="0 0 24 24" fill="none">
                    <path d="M12 2L4.5 5.5L3.5 13L7 19.5L12 22L17 19.5L20.5 13L19.5 5.5L12 2Z" fill="#08100d" stroke="#c9a66b" stroke-width="1.4"/>
                    <path d="M7 10L10.5 11.2L10 12.2L6.8 11Z" fill="#18b87a"/>
                    <path d="M17 10L13.5 11.2L14 12.2L17.2 11Z" fill="#18b87a"/>
                    <path d="M12 4V20" stroke="rgba(201,166,107,0.38)" stroke-width="0.9"/>
                  </svg>
                </div>
              </div>
              <div class="hero-kicker">LATVERIAN SANCTUM // MILO</div>
              <h1>What shall we execute?</h1>
              <div class="starter-chips">
                <button class="starter-chip" data-prompt="Check my important emails, deadlines, and draft replies for my confirmation.">
                  <span class="chip-rune">⛨</span><span>Inbox &amp; Deadlines</span>
                </button>
                <button class="starter-chip" data-sync="true" data-prompt="Summarize the synced webpage, list verified facts vs recommendations, and suggest next steps.">
                  <span class="chip-rune">◎</span><span>Analyze Synced Tab</span>
                </button>
                <button class="starter-chip" data-prompt="Amazon par ₹1500 ke andar best power bank find karo.">
                  <span class="chip-rune">⌖</span><span>Amazon Under ₹1500</span>
                </button>
                <button class="starter-chip" data-prompt="Build my prioritized P0-P3 daily plan from saved tasks and schedule.">
                  <span class="chip-rune">◈</span><span>Daily Execution Plan</span>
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
              <textarea id="chatInput" rows="1" placeholder="Speak your command..." aria-label="Command MILO"></textarea>
              <div class="composer-controls">
                <div style="display:flex;align-items:center;gap:6px;">
                  <select id="langSelect" class="doom-select" title="Language">
                    <option value="auto">Auto</option>
                    <option value="en">EN</option>
                    <option value="hinglish">Hinglish</option>
                    <option value="hi">हिंदी</option>
                  </select>
                  <input id="inpFileUpload" type="file" class="hidden" accept=".pdf,.csv,.txt,.md,.json,.py,.js,.png,.jpg,.jpeg,.webp" />
                  <button id="btnAttachFile" class="icon-btn" title="Attach Document or Image" aria-label="Attach file">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
                  </button>
                  <button id="btnVoice" class="icon-btn" title="Voice Input" aria-label="Voice input">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
                  </button>
                </div>
                <div style="display:flex;align-items:center;gap:8px;">
                  <button id="btnStop" class="btn-doom-ghost hidden" style="color:var(--red);border-color:rgba(248,113,113,0.4);">Halt</button>
                  <button id="btnSend" class="btn-doom-primary">Execute ▸</button>
                </div>
              </div>
            </div>
          </div>
        </footer>
      </main>
    </section>

    <!-- View 2: Granted Permissions, Fetched Sites & Logged Emails -->
    <section id="viewPermissions" class="panel-view hidden">
      <div class="panel-wrap">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
          <div>
            <div class="hero-kicker" style="margin-bottom:4px;">AUTHORIZATION &amp; AUDIT</div>
            <h2 style="margin:0;font-size:22px;">Granted Permissions, Sites &amp; Mailbox Logs</h2>
          </div>
          <div style="display:flex;gap:8px;">
            <button id="btnRevokeTabContext" class="btn-doom-ghost" type="button">Revoke Active Tab</button>
            <button id="btnRefreshAudit" class="btn-doom-primary" type="button">↻ Refresh Ledger</button>
          </div>
        </div>

        <div class="panel-grid">
          <div class="doom-card">
            <h3>◎ Permitted &amp; Fetched Sites</h3>
            <div id="permActiveSite" class="log-item" style="margin-bottom:10px;">Loading active sync...</div>
            <div id="permFetchedList" class="log-list"></div>
          </div>

          <div class="doom-card">
            <h3>⛨ Mailbox Access &amp; Logged Emails</h3>
            <div id="permMailMeta" class="log-item" style="margin-bottom:10px;">Loading Gmail scope...</div>
            <div id="permEmailsList" class="log-list"></div>
          </div>
        </div>

        <div class="doom-card">
          <h3>◈ Action &amp; Security Ledger</h3>
          <div id="permAuditList" class="log-list"></div>
        </div>
      </div>
    </section>

    <!-- View 3: Architecture & Spec (Google API Policy Compliant) -->
    <section id="viewSpec" class="panel-view hidden">
      <div class="panel-wrap">
        <div>
          <div class="hero-kicker" style="margin-bottom:4px;">MANIFEST V3 // UNIFIED ARCHITECTURE</div>
          <h1 style="margin:0 0 10px;font-size:28px;">Grounded autonomy with zero-token deterministic speed.</h1>
          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <a class="btn-doom-primary" href="{safe_base}/privacy">Privacy Policy</a>
            <a class="btn-doom-ghost" href="{safe_base}/terms">Terms of Service</a>
            <a class="btn-doom-ghost" href="https://github.com/j08daksh-byte/SEED" target="_blank" rel="noopener noreferrer">GitHub</a>
          </div>
        </div>

        <div class="panel-grid">
          <div class="doom-card">
            <h3>Extension ↔ Web Sync</h3>
            <p class="muted" style="margin:0;font-size:13px;">Active tabs captured via + Page sync directly across extension and website — zero passive tracking.</p>
          </div>
          <div class="doom-card">
            <h3>MILO Mail (OAuth 2.0)</h3>
            <p class="muted" style="margin:0;font-size:13px;">Minimum <code>gmail.modify</code> scope, Fernet token encryption, editable confirmation cards, and SHA-256 send receipts.</p>
          </div>
          <div class="doom-card">
            <h3>Bounded Navigator</h3>
            <p class="muted" style="margin:0;font-size:13px;">Hinglish/English budget parsing, clean merchant searches, CAPTCHA non-bypass, and source-grounded tables.</p>
          </div>
          <div class="doom-card">
            <h3>Zero-Token Fast Paths</h3>
            <p class="muted" style="margin:0;font-size:13px;">Routine shopping prep, daily P0–P3 schedules, calendar invites, tasks, and inbox lists execute in ~15ms using 0 LLM tokens.</p>
          </div>
        </div>

        <div class="doom-card">
          <h3>Google API Limited-Use &amp; Security Architecture</h3>
          <ul style="color:var(--muted);padding-left:18px;margin:0;font-size:13px;line-height:1.75;">
            <li><strong>Per-User Isolation:</strong> Scrypt password hashing, signed Bearer JWT revocation (<code>/api/v1/auth/logout</code>), and per-user data scoping across SQLite, exports, and encrypted OAuth tokens.</li>
            <li><strong>Google API User Data Policy:</strong> Strictly adheres to the <a href="https://developers.google.com/terms/api-services-user-data-policy" target="_blank" rel="noopener noreferrer">Google API Services User Data Policy</a>, including Limited Use requirements. Live mailbox content is gated behind zero-retention compliance.</li>
            <li><strong>Self-Service Deletion:</strong> Disconnect Gmail or permanently delete all data anytime (<code>DELETE /api/v1/account</code>).</li>
          </ul>
        </div>
      </div>
    </section>
  </div>

  <!-- Settings Modal -->
  <div id="modalSettings" class="modal-backdrop hidden" role="dialog" aria-modal="true" aria-label="Workspace Settings">
    <div class="modal-card">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:15px;color:var(--brass-bright);">Sanctum Controls</h3>
        <button id="btnCloseSettings" class="icon-btn" aria-label="Close">✕</button>
      </div>

      <div id="localPairBox" class="modal-section">
        <h4>Local Backend Access</h4>
        <p id="setAuthNote" class="muted" style="margin:0;font-size:12px;">Enter <code>backend/data/.milo_token</code> or click ↗ inside Extension.</p>
        <div style="display:flex;gap:8px;">
          <input id="inpLocalToken" type="password" class="doom-input" placeholder="X-MILO-Token" />
          <button id="btnPairLocal" class="btn-doom-primary">Unlock</button>
        </div>
      </div>

      <div id="prodAuthBox" class="modal-section hidden">
        <h4>Account Session</h4>
        <input id="inpLoginEmail" type="email" class="doom-input" placeholder="Email" />
        <input id="inpLoginPass" type="password" class="doom-input" placeholder="Password" />
        <div style="display:flex;gap:8px;">
          <button id="btnSignIn" class="btn-doom-primary">Sign In</button>
          <button id="btnRegister" class="btn-doom-ghost">Register</button>
        </div>
      </div>

      <div class="modal-section">
        <h4>Active Model</h4>
        <select id="selModel" class="doom-select" style="width:100%;padding:7px 9px;">
          <option value="openai/gpt-oss-120b">openai/gpt-oss-120b (Primary)</option>
          <option value="qwen/qwen3.8-27b">qwen/qwen3.8-27b (Fast)</option>
          <option value="openai/gpt-oss-20b">openai/gpt-oss-20b (Compact)</option>
        </select>
      </div>

      <div class="modal-section">
        <h4>MILO Mail (Gmail OAuth 2.0)</h4>
        <p id="setGmailNote" class="muted" style="margin:0;font-size:12px;">Checking status...</p>
        <div style="display:flex;gap:8px;">
          <button id="btnGmailConnect" class="btn-doom-primary">Connect Gmail</button>
          <button id="btnGmailDisconnect" class="btn-doom-ghost hidden">Disconnect</button>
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

  <script src="/web-assets/doom_fx.js"></script>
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
