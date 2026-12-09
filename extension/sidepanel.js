// MILO Hackathon Edition — Chrome Side Panel Controller

const BACKEND_BASE = (window.MILO_CONFIG?.API_BASE_URL || "http://127.0.0.1:8788").replace(/\/+$/, "");
const RUNTIME_ENV = window.MILO_CONFIG?.ENV || "local";

const state = {
  apiToken: null,
  bearerToken: null,
  authMode: RUNTIME_ENV === "production" ? "bearer_user_session" : "local_token",
  conversationId: null,
  backendOnline: false,
  config: null,
  capturedPage: null,
  attachedDocument: null,
  screenshotAttached: false,
  screenshotDataUrl: null,
  streaming: false,
  abortController: null,
  activePendingActionIds: [],
  pendingOriginPattern: null
};

// DOM References
const el = {
  miloAppRoot: document.getElementById("miloAppRoot"),
  statusBackend: document.getElementById("statusBackend"),
  statusMail: document.getElementById("statusMail"),
  statusWill: document.getElementById("statusWill"),
  btnCapturePage: document.getElementById("btnCapturePage"),
  btnScreenshot: document.getElementById("btnScreenshot"),
  bannerAlert: document.getElementById("bannerAlert"),
  bannerText: document.getElementById("bannerText"),
  bannerActions: document.getElementById("bannerActions"),
  chatFeed: document.getElementById("chatFeed"),
  emptyState: document.getElementById("emptyState"),
  suggestionStrip: document.getElementById("suggestionStrip"),
  attachmentChips: document.getElementById("attachmentChips"),
  chatInput: document.getElementById("chatInput"),
  langSelect: document.getElementById("langSelect"),
  chkAutoLens: document.getElementById("chkAutoLens"),
  inpFileAttach: document.getElementById("inpFileAttach"),
  btnAttachDoc: document.getElementById("btnAttachDoc"),
  btnVoiceMic: document.getElementById("btnVoiceMic"),
  btnStop: document.getElementById("btnStop"),
  btnSend: document.getElementById("btnSend"),
  btnCapabilities: document.getElementById("btnCapabilities"),
  btnHistory: document.getElementById("btnHistory"),
  btnNewChat: document.getElementById("btnNewChat"),
  btnOpenWeb: document.getElementById("btnOpenWeb"),
  btnSettings: document.getElementById("btnSettings"),
  drawerCapabilities: document.getElementById("drawerCapabilities"),
  drawerHistory: document.getElementById("drawerHistory"),
  drawerSettings: document.getElementById("drawerSettings"),
  capabilitiesList: document.getElementById("capabilitiesList"),
  historyList: document.getElementById("historyList"),
  localGroqKeyWrap: document.getElementById("localGroqKeyWrap"),
  lnkProductHome: document.getElementById("lnkProductHome"),
  lnkPrivacyPolicy: document.getElementById("lnkPrivacyPolicy"),
  lnkTermsService: document.getElementById("lnkTermsService"),
  setBackendNote: document.getElementById("setBackendNote"),
  setAiNote: document.getElementById("setAiNote"),
  setQuotaNote: document.getElementById("setQuotaNote"),
  setGmailNote: document.getElementById("setGmailNote"),
  localPairControls: document.getElementById("localPairControls"),
  prodAuthControls: document.getElementById("prodAuthControls"),
  inpAuthEmail: document.getElementById("inpAuthEmail"),
  inpAuthPassword: document.getElementById("inpAuthPassword"),
  btnAuthLogin: document.getElementById("btnAuthLogin"),
  btnAuthRegister: document.getElementById("btnAuthRegister"),
  btnAuthLogout: document.getElementById("btnAuthLogout"),
  btnDeleteAccount: document.getElementById("btnDeleteAccount"),
  inpManualToken: document.getElementById("inpManualToken"),
  btnPairBackend: document.getElementById("btnPairBackend"),
  selModel: document.getElementById("selModel"),
  inpGroqKey: document.getElementById("inpGroqKey"),
  btnSaveGroqKey: document.getElementById("btnSaveGroqKey"),
  btnGmailConnect: document.getElementById("btnGmailConnect"),
  btnGmailDisconnect: document.getElementById("btnGmailDisconnect"),
  chkMailboxConsent: document.getElementById("chkMailboxConsent"),
  chkDemoMode: document.getElementById("chkDemoMode")
};

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function buildMarkdownHtml(raw) {
  const escaped = escapeHtml(raw || "");
  const codeBlocks = [];
  let text = escaped.replace(/```([\s\S]*?)```/g, (_m, code) => {
    const idx = codeBlocks.length;
    codeBlocks.push(`<pre><code>${code.trim()}</code></pre>`);
    return `@@CODEBLOCK_${idx}@@`;
  });

  text = text.replace(/`([^`]+)`/g, "<code>$1</code>");
  text = text.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  text = text.replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s.,!?:;)]|$)/g, "$1<em>$2</em>");
  text = text.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  text = text.replace(/(^|[\s(>])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');

  const lines = text.split("\n");
  const htmlParts = [];
  let listType = null;
  let tableRows = [];

  const closeList = () => {
    if (listType) { htmlParts.push(`</${listType}>`); listType = null; }
  };
  const flushTable = () => {
    if (!tableRows.length) return;
    const rows = tableRows.filter((r) => !/^\|?[\s:-]+(?:\|[\s:-]+)+\|?$/.test(r.trim()));
    if (rows.length) {
      const parseCells = (r) => r.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
      const head = parseCells(rows[0]);
      const body = rows.slice(1);
      htmlParts.push(`<div class="md-table-wrap"><table class="md-table"><thead><tr>${head.map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>${body.map((r) => `<tr>${parseCells(r).map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
    }
    tableRows = [];
  };

  for (const line of lines) {
    const trimmed = line.trim();
    if (/^\|.+\|$/.test(trimmed) || (trimmed.includes("|") && tableRows.length > 0 && /^[\|\s:-]/.test(trimmed))) {
      closeList();
      tableRows.push(trimmed);
      continue;
    }
    flushTable();

    if (/^---+$/.test(trimmed)) {
      closeList();
      htmlParts.push("<hr class='md-hr'/>");
    } else if (/^#{1,2}\s+/.test(trimmed)) {
      closeList();
      htmlParts.push(`<h3 class="md-h">${trimmed.replace(/^#{1,2}\s+/, "")}</h3>`);
    } else if (/^#{3,4}\s+/.test(trimmed)) {
      closeList();
      htmlParts.push(`<h4 class="md-h4">${trimmed.replace(/^#{3,4}\s+/, "")}</h4>`);
    } else if (/^&gt;\s+/.test(trimmed)) {
      closeList();
      htmlParts.push(`<blockquote class="md-quote">${trimmed.replace(/^&gt;\s+/, "")}</blockquote>`);
    } else if (/^[-*•]\s+/.test(trimmed)) {
      if (listType !== "ul") { closeList(); htmlParts.push("<ul>"); listType = "ul"; }
      htmlParts.push(`<li>${trimmed.replace(/^[-*•]\s+/, "")}</li>`);
    } else if (/^\d+[.)]\s+/.test(trimmed)) {
      if (listType !== "ol") { closeList(); htmlParts.push("<ol>"); listType = "ol"; }
      htmlParts.push(`<li>${trimmed.replace(/^\d+[.)]\s+/, "")}</li>`);
    } else {
      closeList();
      if (trimmed) htmlParts.push(`<p>${trimmed}</p>`);
    }
  }
  flushTable();
  closeList();

  let joined = htmlParts.join("");
  codeBlocks.forEach((block, idx) => {
    joined = joined.replace(`@@CODEBLOCK_${idx}@@`, block);
  });
  return joined || "<p></p>";
}

// Safe markdown formatter (escapes all HTML first)
function formatMarkdown(raw) {
  const html = buildMarkdownHtml(raw);
  if (typeof DOMPurify !== "undefined" && DOMPurify.sanitize) {
    return DOMPurify.sanitize(html, { USE_PROFILES: { html: true }, ADD_ATTR: ["target", "rel"] });
  }
  return html;
}

// Adapted from MILO core/control_room/voice.py (strip_markdown_for_speech)
function stripMarkdownForSpeech(text, maxChars = 480) {
  let s = String(text || "");
  s = s.replace(/\[([^\]]+)\]\([^)]+\)/g, "$1");
  s = s.replace(/`([^`]+)`/g, "$1");
  s = s.replace(/[*_#>]+/g, " ").replace(/\s+/g, " ").trim();
  if (s.length > maxChars) {
    s = s.slice(0, maxChars - 3).replace(/\s+\S*$/, "") + "...";
  }
  return s;
}

function showBanner(text, buttons = [], isError = false) {
  el.bannerText.textContent = text;
  el.bannerAlert.classList.toggle("error", isError);
  el.bannerActions.innerHTML = "";
  buttons.forEach((b) => {
    const btn = document.createElement("button");
    btn.className = b.primary ? "btn-teal-sm" : "btn-ghost-sm";
    btn.textContent = b.label;
    btn.addEventListener("click", b.onClick);
    el.bannerActions.appendChild(btn);
  });
  el.bannerAlert.classList.remove("hidden");
}

function hideBanner() {
  el.bannerAlert.classList.add("hidden");
  el.bannerActions.innerHTML = "";
}

// Backend Auth & API Helper (supports local X-MILO-Token and production per-user Bearer JWT)
async function getStoredTokens() {
  const data = await chrome.storage.local.get(["milo_api_token", "milo_bearer_token"]);
  return {
    apiToken: data.milo_api_token || null,
    bearerToken: data.milo_bearer_token || null
  };
}

async function setStoredToken(token) {
  state.apiToken = token;
  await chrome.storage.local.set({ milo_api_token: token });
}

async function setStoredBearer(token) {
  state.bearerToken = token;
  if (token) {
    await chrome.storage.local.set({ milo_bearer_token: token });
  } else {
    await chrome.storage.local.remove(["milo_bearer_token"]);
  }
}

async function pairWithBackend(manualToken = null) {
  const resp = await fetch(`${BACKEND_BASE}/api/v1/auth/pair`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ manual_token: manualToken || null })
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}));
    throw new Error(err.detail || `Pairing failed (${resp.status})`);
  }
  const data = await resp.json();
  await setStoredToken(data.api_token);
  return data.api_token;
}

async function apiFetch(path, options = {}, retryAuth = true) {
  const stored = await getStoredTokens();
  if (!state.apiToken) state.apiToken = stored.apiToken;
  if (!state.bearerToken) state.bearerToken = stored.bearerToken;

  if (state.authMode === "bearer_user_session") {
    if (!state.bearerToken) {
      throw new Error("Sign in required.");
    }
    const headers = {
      ...(options.headers || {}),
      Authorization: `Bearer ${state.bearerToken}`
    };
    return fetch(`${BACKEND_BASE}${path}`, { ...options, headers });
  }

  if (!state.apiToken) {
    await pairWithBackend();
  }
  const headers = {
    ...(options.headers || {}),
    "X-MILO-Token": state.apiToken
  };
  const resp = await fetch(`${BACKEND_BASE}${path}`, { ...options, headers });
  if (resp.status === 401 && retryAuth) {
    await pairWithBackend();
    return apiFetch(path, options, false);
  }
  return resp;
}

async function refreshBackendStatus() {
  try {
    const healthResp = await fetch(`${BACKEND_BASE}/health`);
    if (!healthResp.ok) throw new Error("Backend unhealthy");
    const healthData = await healthResp.json().catch(() => ({}));
    state.backendOnline = true;
    state.authMode = healthData.env === "production" ? "bearer_user_session" : "local_token";
    el.localPairControls?.classList.toggle("hidden", state.authMode === "bearer_user_session");
    el.prodAuthControls?.classList.toggle("hidden", state.authMode !== "bearer_user_session");
    el.localGroqKeyWrap?.classList.toggle("hidden", state.authMode === "bearer_user_session");
    if (el.lnkProductHome) el.lnkProductHome.href = `${BACKEND_BASE}/`;
    if (el.lnkPrivacyPolicy) el.lnkPrivacyPolicy.href = `${BACKEND_BASE}/privacy`;
    if (el.lnkTermsService) el.lnkTermsService.href = `${BACKEND_BASE}/terms`;

    el.statusBackend.textContent = "● Online";
    el.statusBackend.className = "pill pill-ok";

    let cfgResp;
    try {
      cfgResp = await apiFetch("/api/v1/config/status");
    } catch (pairErr) {
      el.statusBackend.textContent = state.authMode === "bearer_user_session" ? "● Sign In" : "● Pairing Needed";
      el.statusBackend.className = "pill pill-demo";
      const extId = chrome?.runtime?.id || "unknown";
      el.btnAuthLogout?.classList.add("hidden");
      el.btnDeleteAccount?.classList.add("hidden");
      el.setBackendNote.textContent =
        state.authMode === "bearer_user_session"
          ? `Hosted backend online (${BACKEND_BASE}). Sign in or register below.`
          : `Backend online. Enter the local pairing token printed by start_milo.bat (Extension ID: ${extId}).`;
      showBanner(
        state.authMode === "bearer_user_session"
          ? "Sign in inside Settings (⚙) to access your hosted MILO workspace."
          : `First-time setup: open Settings (⚙) and paste the Local Pairing Token from start_milo.bat (or allowlist ID: ${extId}).`,
        [
          {
            label: state.authMode === "bearer_user_session" ? "Sign In" : "Open Pairing Settings",
            primary: true,
            onClick: () => el.drawerSettings.classList.remove("hidden")
          }
        ]
      );
      return;
    }
    if (!cfgResp.ok) {
      if (cfgResp.status === 401 && state.authMode === "bearer_user_session") {
        await setStoredBearer(null);
        return refreshBackendStatus();
      }
      throw new Error("Could not read config status");
    }
    el.btnAuthLogout?.classList.toggle("hidden", state.authMode !== "bearer_user_session");
    el.btnDeleteAccount?.classList.toggle("hidden", state.authMode !== "bearer_user_session");
    const cfg = await cfgResp.json();
    state.config = cfg;

    // Update Mail Pill
    const gmail = cfg.gmail || {};
    if (gmail.connected) {
      el.statusMail.textContent = `Mail: ${gmail.email}`;
      el.statusMail.className = "pill pill-ok";
    } else if (gmail.demo_mode) {
      el.statusMail.textContent = "Mail: DEMO DATA";
      el.statusMail.className = "pill pill-demo";
    } else {
      el.statusMail.textContent = "Mail: Disconnected";
      el.statusMail.className = "pill pill-muted";
    }

    // Update Settings Drawer
    el.setBackendNote.textContent = `Connected & authenticated on ${BACKEND_BASE}`;
    const ai = cfg.ai || {};
    el.setAiNote.textContent = ai.configured
      ? `${ai.status_note} | Vision: ${ai.supports_vision ? ai.vision_model : "Text-only"}`
      : "GROQ_API_KEY missing. Enter it below to activate AI responses.";
    const quota = cfg.quota;
    if (quota) {
      const tokMax = Number(quota.max_tpd || quota.user_max_tpd || 160000);
      const tokUsed = Math.max(Number(quota.day_tokens || 0), Number(quota.user_day_tokens || 0));
      const tokRem = Math.max(0, tokMax - tokUsed);
      const reqUsed = Number(quota.user_day_requests || 0);
      const willPts = 1000 + reqUsed * 25;
      if (el.statusWill) {
        el.statusWill.textContent = `⟡ XP ${willPts.toLocaleString()} · ${tokRem.toLocaleString()}`;
        el.statusWill.title = `Click for XP Rewards & Spin Wheel · ${tokRem.toLocaleString()} / ${tokMax.toLocaleString()} daily tokens remaining`;
      }
      if (el.setQuotaNote) {
        el.setQuotaNote.textContent =
          `Quota: ${tokUsed.toLocaleString()} / ${tokMax.toLocaleString()} est. tokens ` +
          `(${quota.day_requests || quota.user_day_requests}/${quota.max_rpd || quota.user_max_rpd} reqs) · Resets ${quota.next_daily_reset_utc} (in ${quota.daily_reset_in})`;
      }
    }
    if (ai.default_model) {
      el.selModel.value = ai.default_model;
    }

    el.setGmailNote.textContent = gmail.connected
      ? `Connected as ${gmail.email}`
      : gmail.setup_required
        ? gmail.setup_required
        : "OAuth configured — click Connect Gmail to authorize your test mailbox.";

    el.btnGmailConnect.classList.toggle("hidden", Boolean(gmail.connected));
    el.btnGmailDisconnect.classList.toggle("hidden", !gmail.connected);
    el.chkMailboxConsent.checked = Boolean(cfg.preferences?.mailbox_ai_consent);
    el.chkDemoMode.checked = Boolean(cfg.preferences?.demo_mode);
    if (cfg.preferences?.preferred_language) {
      el.langSelect.value = cfg.preferences.preferred_language;
    }

    hideBanner();
  } catch (err) {
    state.backendOnline = false;
    el.statusBackend.textContent = "● Offline";
    el.statusBackend.className = "pill pill-err";
    el.setBackendNote.textContent = `Offline: ${err.message}`;
    const offlineMsg =
      state.authMode === "bearer_user_session"
        ? `MILO service (${BACKEND_BASE}) is waking up or unreachable. Retry in a few seconds.`
        : "Local MILO backend (127.0.0.1:8788) is offline. Run start_milo.bat and retry.";
    showBanner(
      offlineMsg,
      [{ label: "Retry", primary: true, onClick: refreshBackendStatus }],
      true
    );
  }
}

// Page Lens & Permission Management
function updateLensUI() {
  if (el.btnCapturePage) {
    el.btnCapturePage.classList.toggle("active", Boolean(state.capturedPage));
    el.btnCapturePage.textContent = state.capturedPage ? "Page ✓" : "+ Page";
  }
  renderAttachmentChips();
}

function renderAttachmentChips() {
  const chips = [];
  if (state.capturedPage && (el.chkAutoLens?.checked ?? true)) {
    chips.push({
      label: `Page: ${(state.capturedPage.title || state.capturedPage.url || "Active Tab").slice(0, 30)}`,
      onRemove: () => {
        state.capturedPage = null;
        updateLensUI();
      }
    });
  }
  if (state.attachedDocument) {
    chips.push({
      label: `Doc: ${state.attachedDocument.filename.slice(0, 24)}`,
      onRemove: () => {
        state.attachedDocument = null;
        renderAttachmentChips();
      }
    });
  }
  if (state.screenshotAttached) {
    chips.push({
      label: state.screenshotDataUrl ? "Screenshot attached (vision ready)" : "Screenshot attached (text-only disclosure)",
      onRemove: () => {
        state.screenshotAttached = false;
        state.screenshotDataUrl = null;
        renderAttachmentChips();
      }
    });
  }
  el.attachmentChips.innerHTML = "";
  el.attachmentChips.classList.toggle("hidden", chips.length === 0);
  chips.forEach((c) => {
    const span = document.createElement("span");
    span.className = "attach-chip";
    span.innerHTML = `<span>${escapeHtml(c.label)}</span>`;
    const x = document.createElement("button");
    x.className = "icon-btn";
    x.style.width = "16px";
    x.style.height = "16px";
    x.textContent = "✕";
    x.addEventListener("click", c.onRemove);
    span.appendChild(x);
    el.attachmentChips.appendChild(span);
  });
}

function syncLatestPageContext(page) {
  if (!page || !state.backendOnline) return;
  const payload = {
    url: page.url || "",
    title: page.title || "",
    text: (page.text || "").slice(0, 6000),
    selection: (page.selection || "").slice(0, 1500),
    headings: Array.isArray(page.headings) ? page.headings.slice(0, 12) : [],
    pageKind: page.pageKind || "webpage",
    extractedItems: Array.isArray(page.extractedItems) ? page.extractedItems.slice(0, 8) : []
  };
  apiFetch("/api/v1/context/latest", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  }).catch(() => {});
}

async function captureActivePage() {
  const resp = await chrome.runtime.sendMessage({ type: "CAPTURE_ACTIVE_TAB" });
  if (resp?.ok) {
    state.capturedPage = resp.page;
    state.pendingOriginPattern = null;
    updateLensUI();
    hideBanner();
    syncLatestPageContext(resp.page);
    return true;
  }

  if (resp?.reason === "restricted_page") {
    showBanner(resp.message, [{ label: "Dismiss", primary: false, onClick: hideBanner }]);
    return false;
  }

  if (resp?.reason === "permission_needed") {
    state.pendingOriginPattern = resp.originPattern || null;
    const buttons = [];
    if (resp.originPattern) {
      buttons.push({
        label: "Grant Access to This Site",
        primary: true,
        onClick: async () => {
          const granted = await chrome.permissions.request({ origins: [resp.originPattern] });
          if (granted) {
            await captureActivePage();
          }
        }
      });
    }
    buttons.push({ label: "Dismiss", primary: false, onClick: hideBanner });
    showBanner(resp.message, buttons);
    return false;
  }

  showBanner(resp?.message || "Could not capture active tab.", [{ label: "Dismiss", primary: false, onClick: hideBanner }]);
  return false;
}

async function attachScreenshot() {
  const resp = await chrome.runtime.sendMessage({ type: "CAPTURE_SCREENSHOT" });
  if (!resp?.ok) {
    showBanner(resp?.message || "Screenshot unavailable.", [{ label: "Dismiss", primary: false, onClick: hideBanner }]);
    return;
  }
  state.screenshotAttached = true;
  const supportsVision = Boolean(state.config?.ai?.supports_vision);
  state.screenshotDataUrl = supportsVision ? (resp.dataUrl || null) : null;
  renderAttachmentChips();
  if (!supportsVision) {
    showBanner(
      "Screenshot captured, but the active Groq model is text-only. MILO will disclose this honestly and rely on captured DOM text instead of claiming visual inspection.",
      [{ label: "OK", primary: false, onClick: hideBanner }]
    );
  }
}

// Listen for tab switching / navigation from background.js
chrome.runtime.onMessage.addListener((msg) => {
  if (msg.type === "TAB_CHANGED") {
    if (state.capturedPage) {
      state.capturedPage = null;
      updateLensUI();
    }
  }
});

// Chat Rendering & Inline Action Cards
function scrollToBottom() {
  el.chatFeed.scrollTop = el.chatFeed.scrollHeight;
}

function appendUserMessage(text) {
  el.emptyState.classList.add("hidden");
  const div = document.createElement("div");
  div.className = "msg msg-user";
  div.textContent = text;
  el.chatFeed.appendChild(div);
  scrollToBottom();
}

function createAssistantTurnContainer() {
  el.emptyState.classList.add("hidden");
  const wrap = document.createElement("div");
  wrap.className = "msg";

  const bubble = document.createElement("div");
  bubble.className = "msg-assistant";

  const liveStatus = document.createElement("div");
  liveStatus.className = "live-status-line hidden";
  liveStatus.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" style="animation:spSpin 2s linear infinite;flex-shrink:0;"><circle cx="12" cy="12" r="10" stroke="rgba(201,166,107,0.45)" stroke-width="1.4" stroke-dasharray="4 3"/><circle cx="12" cy="12" r="6" stroke="#18b87a" stroke-width="1.6" stroke-dasharray="14 6"/></svg><span class="live-status-text" style="color:var(--brass);"></span>`;

  const contentDiv = document.createElement("div");
  contentDiv.className = "msg-content";
  contentDiv.innerHTML = "<p class='muted'>Thinking...</p>";

  const sourcesDiv = document.createElement("div");
  sourcesDiv.className = "sources-row hidden";

  const speakBtn = document.createElement("button");
  speakBtn.className = "speak-btn hidden";
  speakBtn.textContent = "Listen";
  speakBtn.addEventListener("click", () => {
    if (!("speechSynthesis" in window)) return;
    if (window.speechSynthesis.speaking) {
      window.speechSynthesis.cancel();
      speakBtn.textContent = "Listen";
      return;
    }
    const clean = stripMarkdownForSpeech(contentDiv.innerText || "");
    if (!clean) return;
    const utter = new SpeechSynthesisUtterance(clean);
    utter.lang = el.langSelect.value === "hi" ? "hi-IN" : "en-IN";
    utter.onend = () => { speakBtn.textContent = "Listen"; };
    utter.onerror = () => { speakBtn.textContent = "Listen"; };
    speakBtn.textContent = "Stop";
    window.speechSynthesis.speak(utter);
  });

  bubble.appendChild(liveStatus);
  bubble.appendChild(contentDiv);
  bubble.appendChild(speakBtn);
  bubble.appendChild(sourcesDiv);
  wrap.appendChild(bubble);

  const cardsContainer = document.createElement("div");
  cardsContainer.style.display = "flex";
  cardsContainer.style.flexDirection = "column";
  cardsContainer.style.gap = "8px";
  wrap.appendChild(cardsContainer);

  el.chatFeed.appendChild(wrap);
  scrollToBottom();
  return { wrap, liveStatus, contentDiv, sourcesDiv, cardsContainer };
}

function setLiveStatus(liveStatusEl, label) {
  if (!liveStatusEl) return;
  if (!label) {
    liveStatusEl.classList.add("hidden");
    return;
  }
  const txt = liveStatusEl.querySelector(".live-status-text");
  if (txt) txt.textContent = label;
  liveStatusEl.classList.remove("hidden");
}

function renderActionCard(container, card) {
  const div = document.createElement("div");
  div.className = "action-card";

  if (card.type === "email_confirm") {
    const badgeClass = card.is_demo ? "demo" : "card-badge";
    const badgeText = card.is_demo ? "DEMO DATA" : "LIVE GMAIL";
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">${card.draft_saved ? "Draft Saved — Review & Send" : "Confirm Email Before Sending"}</span>
        <span class="card-badge ${badgeClass}">${badgeText}</span>
      </div>
      <label class="field-label">To</label>
      <input class="input-field fld-to" value="${escapeHtml(card.to)}" />
      <label class="field-label">Subject</label>
      <input class="input-field fld-sub" value="${escapeHtml(card.subject)}" />
      <label class="field-label">Message Body</label>
      <textarea class="textarea-field fld-body">${escapeHtml(card.body)}</textarea>
      <div class="card-actions">
        <button class="btn-teal-sm btn-confirm-send">Confirm & Send</button>
        <button class="btn-ghost-sm btn-save-draft">Save Draft</button>
        <button class="btn-ghost-sm btn-cancel-act">Cancel</button>
      </div>
      <div class="muted card-result hidden"></div>
    `;

    const btnSend = div.querySelector(".btn-confirm-send");
    const btnDraft = div.querySelector(".btn-save-draft");
    const btnCancel = div.querySelector(".btn-cancel-act");
    const resultEl = div.querySelector(".card-result");
    const fldTo = div.querySelector(".fld-to");
    const fldSub = div.querySelector(".fld-sub");
    const fldBody = div.querySelector(".fld-body");

    btnSend.addEventListener("click", async () => {
      btnSend.disabled = true;
      btnDraft.disabled = true;
      btnCancel.disabled = true;
      btnSend.textContent = "Sending...";
      try {
        const resp = await apiFetch(`/api/v1/actions/${card.action_id}/confirm`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            to: fldTo.value,
            subject: fldSub.value,
            body: fldBody.value,
            save_as_draft_only: false
          })
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || "Send failed");
        const badge = div.querySelector(".card-badge");
        badge.className = "card-badge verified";
        badge.textContent = data.result?.is_demo ? "DEMO SENT" : "VERIFIED SENT";
        const receiptHash = data.receipt_sha256 || data.result?.receipt_sha256 || "";
        const payloadHash = data.executed_payload_sha256 || data.result?.executed_payload_sha256 || "";
        resultEl.innerHTML = "";
        const recBox = document.createElement("div");
        recBox.className = "receipt-box";
        recBox.innerHTML = data.result?.is_demo
          ? `<strong>Demo Simulation Receipt</strong><span>ID: ${escapeHtml(data.result?.sent?.id || data.action_id)} · No real email transmitted</span>`
          : `<strong>Verified Gmail API Receipt</strong><span>Msg ID: ${escapeHtml(data.result?.sent?.id || "")} · Thread: ${escapeHtml(data.result?.sent?.threadId || "")}</span>`;
        if (receiptHash || payloadHash) {
          const hSpan = document.createElement("span");
          hSpan.className = "receipt-hash";
          hSpan.textContent = `Receipt SHA-256: ${(receiptHash || payloadHash).slice(0, 24)}…`;
          recBox.appendChild(hSpan);
        }
        resultEl.appendChild(recBox);
        resultEl.classList.remove("hidden");
        div.querySelector(".card-actions").classList.add("hidden");
      } catch (err) {
        btnSend.disabled = false;
        btnDraft.disabled = false;
        btnCancel.disabled = false;
        btnSend.textContent = "Confirm & Send";
        resultEl.textContent = `Error: ${err.message}`;
        resultEl.classList.remove("hidden");
      }
    });

    btnDraft.addEventListener("click", async () => {
      btnDraft.disabled = true;
      try {
        const resp = await apiFetch(`/api/v1/actions/${card.action_id}/confirm`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            to: fldTo.value,
            subject: fldSub.value,
            body: fldBody.value,
            save_as_draft_only: true
          })
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || "Draft save failed");
        resultEl.textContent = `Draft saved (${data.result?.draft?.draftId}). You can still edit and send above.`;
        resultEl.classList.remove("hidden");
      } catch (err) {
        resultEl.textContent = `Error: ${err.message}`;
        resultEl.classList.remove("hidden");
      } finally {
        btnDraft.disabled = false;
      }
    });

    btnCancel.addEventListener("click", async () => {
      await apiFetch(`/api/v1/actions/${card.action_id}/cancel`, { method: "POST" }).catch(() => {});
      div.querySelector(".card-actions").classList.add("hidden");
      resultEl.textContent = "Cancelled — email was not sent.";
      resultEl.classList.remove("hidden");
    });
  } else if (card.type === "email_list") {
    const badgeClass = card.is_demo ? "demo" : "card-badge";
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">Mailbox Results (${card.items?.length || 0})</span>
        <span class="card-badge ${badgeClass}">${card.is_demo ? "DEMO DATA" : "LIVE GMAIL"}</span>
      </div>
    `;
    (card.items || []).forEach((item) => {
      const row = document.createElement("div");
      row.className = "email-row";
      row.innerHTML = `
        <div class="email-row-sub">${item.unread ? "● " : ""}${escapeHtml(item.subject)}</div>
        <div class="email-row-meta">${escapeHtml(item.from)} · ${escapeHtml((item.snippet || "").slice(0, 90))}</div>
        <div class="card-actions" style="margin-top:4px;">
          <button class="btn-ghost-sm btn-sum">Summarize & Deadlines</button>
          <button class="btn-ghost-sm btn-rep">Draft Reply</button>
        </div>
      `;
      row.querySelector(".btn-sum").addEventListener("click", () => {
        sendMessage(`Read thread ${item.threadId} and extract key points, deadlines, and action items.`);
      });
      row.querySelector(".btn-rep").addEventListener("click", () => {
        sendMessage(`Read thread ${item.threadId} and draft a polite, clear reply for my confirmation.`);
      });
      div.appendChild(row);
    });
  } else if (card.type === "label_confirm") {
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">Confirm Label / Archive Change</span>
        <span class="card-badge ${card.is_demo ? "demo" : ""}">${card.is_demo ? "DEMO DATA" : "LIVE GMAIL"}</span>
      </div>
      <div class="muted">${escapeHtml(card.reason)} (ID: ${escapeHtml(card.message_or_thread_id)})</div>
      <div class="muted">Add: ${escapeHtml((card.add_labels || []).join(", ") || "none")} | Remove: ${escapeHtml((card.remove_labels || []).join(", ") || "none")}</div>
      <div class="card-actions">
        <button class="btn-teal-sm btn-apply">Apply Change</button>
        <button class="btn-ghost-sm btn-cancel">Cancel</button>
      </div>
      <div class="muted card-result hidden"></div>
    `;
    const btnApply = div.querySelector(".btn-apply");
    const btnCancel = div.querySelector(".btn-cancel");
    const resultEl = div.querySelector(".card-result");
    btnApply.addEventListener("click", async () => {
      btnApply.disabled = true;
      try {
        const resp = await apiFetch(`/api/v1/actions/${card.action_id}/confirm`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({})
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || "Label change failed");
        resultEl.textContent = "Verified label update applied.";
        resultEl.classList.remove("hidden");
        div.querySelector(".card-actions").classList.add("hidden");
      } catch (err) {
        btnApply.disabled = false;
        resultEl.textContent = `Error: ${err.message}`;
        resultEl.classList.remove("hidden");
      }
    });
    btnCancel.addEventListener("click", async () => {
      await apiFetch(`/api/v1/actions/${card.action_id}/cancel`, { method: "POST" }).catch(() => {});
      div.querySelector(".card-actions").classList.add("hidden");
      resultEl.textContent = "Cancelled.";
      resultEl.classList.remove("hidden");
    });
  } else if (card.type === "navigator_open") {
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">MILO Navigator — ${escapeHtml(card.site_name)}</span>
        <span class="card-badge">${card.max_budget ? `Budget ≤ ${escapeHtml(card.currency)} ${escapeHtml(card.max_budget)}` : "Approved Site"}</span>
      </div>
      <div class="muted">${escapeHtml(card.note)}</div>
      <div class="card-actions">
        <button class="btn-teal-sm btn-open-research">Open & Research</button>
        <button class="btn-ghost-sm btn-cap-compare">Capture Active Tab & Compare</button>
      </div>
      <div class="muted card-result hidden"></div>
    `;
    const resEl = div.querySelector(".card-result");

    async function runGroundedComparisonFromPage(page) {
      if (!page) return;
      if (page.captchaDetected) {
        resEl.textContent = "CAPTCHA / human verification detected on page. Please complete it manually — MILO never bypasses CAPTCHAs.";
        resEl.classList.remove("hidden");
        return;
      }
      state.capturedPage = page;
      updateLensUI();
      syncLatestPageContext(page);
      const compResp = await apiFetch("/api/v1/navigator/compare", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          items: page.extractedItems || [],
          max_budget: card.max_budget || null,
          source_url: page.url || card.url
        })
      });
      const compData = await compResp.json().catch(() => ({}));
      if (compData.items && compData.items.length > 0) {
        renderActionCard(container, { type: "comparison_table", ...compData });
        resEl.textContent = `Collected ${compData.items.length} observed listing(s) from ${card.site_name}.`;
        resEl.classList.remove("hidden");
        // Pass ONLY compact structured listings to AI (avoid raw DOM bloat / HTTP 413)
        sendMessage(
          `Briefly compare these ${compData.items.length} observed ${card.site_name} products` +
            (card.max_budget ? ` under ${card.currency} ${card.max_budget}` : "") +
            " and highlight the top pick, noting Sponsored tags or missing ratings.",
          {
            url: page.url || card.url,
            title: page.title || `${card.site_name} Results`,
            pageKind: "ecommerce_listing",
            extractedItems: compData.items.slice(0, 8)
          }
        );
      } else {
        resEl.textContent = "Opened page, but no structured product cards were extracted automatically. Select items or click Capture Page once results finish rendering.";
        resEl.classList.remove("hidden");
      }
    }

    div.querySelector(".btn-open-research").addEventListener("click", async () => {
      resEl.textContent = `Opening ${card.site_name} search tab...`;
      resEl.classList.remove("hidden");
      const r = await chrome.runtime.sendMessage({ type: "OPEN_AND_COLLECT_APPROVED_SEARCH", url: card.url });
      if (!r?.ok) {
        resEl.textContent = r?.message || "Could not open tab.";
        return;
      }
      if (r.needsPermission && r.originPattern) {
        resEl.innerHTML = "";
        const msgSpan = document.createElement("span");
        msgSpan.textContent = `Tab opened. Grant read access on ${card.site_domain} to extract & compare visible listings: `;
        const grantBtn = document.createElement("button");
        grantBtn.className = "btn-teal-sm";
        grantBtn.textContent = "Grant Site Access & Compare";
        grantBtn.addEventListener("click", async () => {
          const ok = await chrome.permissions.request({ origins: [r.originPattern] });
          if (ok) {
            const cap = await chrome.runtime.sendMessage({ type: "CAPTURE_ACTIVE_TAB" });
            if (cap?.ok) await runGroundedComparisonFromPage(cap.page);
          }
        });
        resEl.appendChild(msgSpan);
        resEl.appendChild(grantBtn);
        return;
      }
      await runGroundedComparisonFromPage(r.page);
    });

    div.querySelector(".btn-cap-compare").addEventListener("click", async () => {
      const ok = await captureActivePage();
      if (ok && state.capturedPage) {
        await runGroundedComparisonFromPage(state.capturedPage);
      }
    });
  } else if (card.type === "comparison_table") {
    const rowsHtml = (card.items || [])
      .map((it) => {
        const budgetTag =
          it.within_budget === true
            ? "<span class='card-badge verified'>In Budget</span>"
            : it.within_budget === false
              ? "<span class='card-badge demo'>Over</span>"
              : "";
        const spTag = it.sponsored ? " <span class='card-badge demo'>Sponsored</span>" : "";
        return `
        <tr>
          <td><a href="${escapeHtml(it.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(it.title.slice(0, 48))}</a>${spTag}</td>
          <td>${escapeHtml(it.price)} ${budgetTag}</td>
          <td>${escapeHtml(it.rating)}</td>
        </tr>`;
      })
      .join("");
    const rec = card.recommendation;
    const recHtml = rec
      ? `<div class="rec-banner"><strong>Top Observed Pick:</strong> <a href="${escapeHtml(rec.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(rec.title.slice(0, 56))}</a> — ${escapeHtml(rec.reason)}</div>`
      : "";
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">Observed Page Comparison (${card.observed_count || 0})</span>
        <span class="card-badge">GROUNDED DOM</span>
      </div>
      <table class="comp-table">
        <thead><tr><th>Item</th><th>Price</th><th>Rating</th></tr></thead>
        <tbody>${rowsHtml}</tbody>
      </table>
      ${recHtml}
      <div class="muted">${escapeHtml(card.disclaimer)}</div>
    `;
  } else if (card.type === "consent_required") {
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">${escapeHtml(card.title)}</span>
        <span class="card-badge demo">PRIVACY GUARD</span>
      </div>
      <div class="muted">${escapeHtml(card.description)}</div>
      <div class="card-actions">
        <button class="btn-teal-sm btn-allow">Allow AI Mailbox Access</button>
      </div>
    `;
    div.querySelector(".btn-allow").addEventListener("click", async () => {
      await apiFetch("/api/v1/config/preferences", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mailbox_ai_consent: el.chkMailboxConsent.checked !== undefined ? true : true })
      });
      await refreshBackendStatus();
      div.querySelector(".card-actions").innerHTML = "<span class='card-badge verified'>Consent Granted — Retry your request</span>";
    });
  } else if (card.type === "document_ready") {
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">${escapeHtml(card.title || "Generated Report")}</span>
        <span class="card-badge verified">${escapeHtml((card.format || "pdf").toUpperCase())}</span>
      </div>
      <div class="muted">${escapeHtml(card.filename)} (${card.byte_size || 0} bytes)</div>
      <div class="card-actions">
        <button class="btn-teal-sm btn-dl-export">Download ${escapeHtml((card.format || "pdf").toUpperCase())}</button>
      </div>
    `;
    div.querySelector(".btn-dl-export").addEventListener("click", () => downloadProtectedExport(card.download_path, card.filename));
  } else if (card.type === "calendar_event") {
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">${escapeHtml(card.title)}</span>
        <span class="card-badge">CALENDAR</span>
      </div>
      <div class="muted">Start: ${escapeHtml(card.start_iso)}</div>
      <div class="card-actions">
        <a class="btn-teal-sm" style="text-decoration:none;" href="${escapeHtml(card.google_calendar_url)}" target="_blank" rel="noopener noreferrer">Add to Google Calendar</a>
        <button class="btn-ghost-sm btn-dl-ics">Download .ics</button>
      </div>
    `;
    div.querySelector(".btn-dl-ics").addEventListener("click", () => downloadProtectedExport(card.ics_download_path, card.ics_filename));
  } else if (card.type === "form_confirm") {
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">Form Assist — Review Before Filling</span>
        <span class="card-badge demo">NO AUTO-SUBMIT</span>
      </div>
      <div class="form-fields-wrap" style="display:flex;flex-direction:column;gap:6px;"></div>
      <div class="card-actions">
        <button class="btn-teal-sm btn-fill-form">Fill Permitted Form</button>
        <button class="btn-ghost-sm btn-cancel-form">Cancel</button>
      </div>
      <div class="muted card-result hidden"></div>
    `;
    const wrap = div.querySelector(".form-fields-wrap");
    (card.fields || []).forEach((f) => {
      const row = document.createElement("div");
      row.innerHTML = `<label class="field-label">${escapeHtml(f.label)}</label><input class="input-field form-val" data-sel="${escapeHtml(f.selector)}" value="${escapeHtml(f.value)}" />`;
      wrap.appendChild(row);
    });
    const resEl = div.querySelector(".card-result");
    div.querySelector(".btn-fill-form").addEventListener("click", async () => {
      const items = Array.from(div.querySelectorAll(".form-val")).map((inp) => ({
        selector: inp.dataset.sel,
        value: inp.value
      }));
      const r = await chrome.runtime.sendMessage({ type: "FILL_PERMITTED_FORM", fields: items });
      resEl.textContent = r?.ok ? `Filled ${r.filled} form field(s). Please review and submit manually.` : (r?.message || "Form fill blocked.");
      resEl.classList.remove("hidden");
    });
    div.querySelector(".btn-cancel-form").addEventListener("click", () => {
      div.querySelector(".card-actions").classList.add("hidden");
      resEl.textContent = "Cancelled — page form untouched.";
      resEl.classList.remove("hidden");
    });
  } else if (card.type === "daily_plan") {
    const blocks = card.scheduled_blocks || [];
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">Daily Execution Plan (${escapeHtml(card.date || "")})</span>
        <span class="card-badge">${blocks.length} Scheduled</span>
      </div>
      <div class="plan-rows" style="display:flex;flex-direction:column;gap:6px;"></div>
    `;
    const rows = div.querySelector(".plan-rows");
    if (blocks.length === 0) {
      rows.innerHTML = "<div class='muted'>No pending tasks scheduled yet. Ask MILO to add tasks with priorities or deadlines.</div>";
    } else {
      blocks.forEach((b) => {
        const row = document.createElement("div");
        row.className = "email-row";
        row.innerHTML = `
          <div class="card-head">
            <span class="email-row-sub">${escapeHtml(b.start_time)}–${escapeHtml(b.end_time)} · ${escapeHtml(b.title)}</span>
            <span class="card-badge">${escapeHtml(b.priority)} (${escapeHtml(b.score)})</span>
          </div>
          <div class="card-actions"><button class="btn-ghost-sm btn-done-task">Mark Done</button></div>
        `;
        const btnDone = row.querySelector(".btn-done-task");
        btnDone.addEventListener("click", async () => {
          btnDone.disabled = true;
          await apiFetch(`/api/v1/tasks/${encodeURIComponent(b.task_id)}/complete`, { method: "POST" });
          btnDone.textContent = "✓ Completed";
        });
        rows.appendChild(row);
      });
    }
  }

  container.appendChild(div);
  scrollToBottom();
}

function renderSuggestions(items) {
  el.suggestionStrip.innerHTML = "";
  if (!items || items.length === 0) {
    el.suggestionStrip.classList.add("hidden");
    return;
  }
  el.suggestionStrip.classList.remove("hidden");
  items.forEach((text) => {
    const btn = document.createElement("button");
    btn.className = "suggestion-pill";
    btn.textContent = text;
    btn.addEventListener("click", () => sendMessage(text));
    el.suggestionStrip.appendChild(btn);
  });
}

async function downloadProtectedExport(downloadPath, filename) {
  try {
    const resp = await apiFetch(downloadPath);
    if (!resp.ok) throw new Error(`Download failed (${resp.status})`);
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
  } catch (err) {
    showBanner(`Download failed: ${err.message}`, [{ label: "Dismiss", primary: false, onClick: hideBanner }], true);
  }
}

function renderMissionControlCard(parentEl, mc, cardsContainer) {
  if (!parentEl || !mc) return;
  const det = document.createElement("details");
  det.className = "mc-card";
  const stepsCnt = (mc.steps || []).length;
  const recCnt = (mc.receipts || []).length;
  const secStr = typeof mc.elapsed_ms === "number" ? ` · ${(mc.elapsed_ms / 1000).toFixed(2)}s` : "";
  const statusTag = mc.status === "cancelled" ? "CANCELLED" : (mc.verifier?.passed ? "Verified" : "Guarded");

  const summary = document.createElement("summary");
  summary.className = "mc-summary";
  const okCount = (mc.succeeded_tools || []).length;
  const failCount = (mc.failed_or_blocked_tools || []).length;
  const stepLabel = failCount > 0 ? `${okCount} ok / ${failCount} blocked` : `${okCount} succeeded`;
  const estSaved = mc.estimated_manual_steps_saved ?? 0;
  summary.textContent = `🎛 Mission Control · ${statusTag} · ${stepLabel} · ${recCnt} receipt(s)${secStr} · ~${estSaved} est. steps saved ▾`;
  det.appendChild(summary);

  const body = document.createElement("div");
  body.className = "mc-body";
  const stepsHtml = (mc.steps || [])
    .map(
      (s) =>
        `<div class="mc-step"><span>${s.ok ? "✓" : "!"} <strong>${escapeHtml(s.name)}</strong> — ${escapeHtml(s.summary)}</span><span class="pill ${s.permission_level === "CONSEQUENTIAL_MUTATION" ? "pill-demo" : "pill-muted"}">${escapeHtml(s.permission_level || "READ_ONLY")}</span></div>`
    )
    .join("");
  const recHtml = (mc.receipts || [])
    .map((r) => `<code>${escapeHtml(r.kind)}:${escapeHtml(r.id)}</code>`)
    .join(" ");

  body.innerHTML = `
    <div class="mc-row"><strong>Objective:</strong> ${escapeHtml(mc.objective || "")}</div>
    ${stepsHtml ? `<div class="mc-row"><strong>Execution Steps:</strong></div>${stepsHtml}` : ""}
    <div class="mc-row"><strong>Integrity Review:</strong> ${escapeHtml(mc.verifier?.note || "")}</div>
    <div class="mc-row"><strong>Approval Gate:</strong> ${mc.approval_required ? "Human approval required before external action" : "No irreversible external mutation"}</div>
    ${recHtml ? `<div class="mc-row"><strong>Artifacts / IDs:</strong> ${recHtml}</div>` : ""}
    <div class="mc-note">${escapeHtml(mc.irreversible_note || "")}</div>
  `;

  if ((mc.pending_action_ids || []).length > 0) {
    const cancelBtn = document.createElement("button");
    cancelBtn.className = "btn-ghost-sm";
    cancelBtn.style.alignSelf = "flex-start";
    cancelBtn.textContent = `Cancel Pending Approval (${mc.pending_action_ids.length})`;
    cancelBtn.addEventListener("click", async () => {
      cancelBtn.disabled = true;
      for (const aid of mc.pending_action_ids) {
        await apiFetch(`/api/v1/actions/${aid}/cancel`, { method: "POST" }).catch(() => {});
      }
      cancelBtn.textContent = "Pending Actions Cancelled";
      cardsContainer?.querySelectorAll(".card-actions").forEach((elA) => elA.classList.add("hidden"));
    });
    body.appendChild(cancelBtn);
  }

  det.appendChild(body);
  parentEl.appendChild(det);
}

// Streaming Send Flow
async function sendMessage(overrideText = null, overridePageContext = undefined) {
  if (state.streaming) return;
  const text = (overrideText !== null ? overrideText : el.chatInput.value).trim();
  if (!text) return;

  if (overrideText === null) {
    el.chatInput.value = "";
    el.chatInput.style.height = "auto";
  }

  appendUserMessage(text);
  const turn = createAssistantTurnContainer();
  state.streaming = true;
  el.miloAppRoot?.classList.add("casting");
  state.abortController = new AbortController();
  state.activePendingActionIds = [];
  el.btnSend.disabled = true;
  el.btnSend.classList.add("hidden");
  el.btnStop?.classList.remove("hidden");

  let accumulatedText = "";
  try {
    const resolvedPage =
      overridePageContext !== undefined
        ? overridePageContext
        : (el.chkAutoLens?.checked ?? true)
          ? state.capturedPage
          : null;
    const payload = {
      conversation_id: state.conversationId,
      message: text,
      language_pref: el.langSelect.value,
      page_context: resolvedPage,
      attached_document: state.attachedDocument,
      screenshot_attached: state.screenshotAttached,
      screenshot_data_url: state.screenshotDataUrl,
      model_override: el.selModel.value
    };

    const resp = await apiFetch("/api/v1/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: state.abortController.signal
    });

    if (!resp.ok || !resp.body) {
      const errData = await resp.json().catch(() => ({}));
      throw new Error(errData.detail || `Backend returned ${resp.status}`);
    }

    const reader = resp.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const frames = buffer.split("\n\n");
      buffer = frames.pop() || "";
      for (const frame of frames) {
        const lines = frame.split("\n");
        let eventName = "message";
        let dataRaw = "";
        for (const l of lines) {
          if (l.startsWith("event:")) eventName = l.slice(6).trim();
          else if (l.startsWith("data:")) dataRaw += l.slice(5).trim();
        }
        if (!dataRaw) continue;
        let data;
        try {
          data = JSON.parse(dataRaw);
        } catch {
          continue;
        }

        if (eventName === "session") {
          state.conversationId = data.conversation_id;
        } else if (eventName === "status") {
          if (data.stage !== "fast_path") {
            setLiveStatus(turn.liveStatus, data.label || "Working...");
          }
        } else if (eventName === "tool_start") {
          setLiveStatus(turn.liveStatus, `Running ${data.name.replace(/_/g, " ")}...`);
        } else if (eventName === "tool_result") {
          setLiveStatus(turn.liveStatus, data.summary || "Processing result...");
        } else if (eventName === "delta") {
          accumulatedText += data.text || "";
          turn.contentDiv.innerHTML = formatMarkdown(accumulatedText);
          scrollToBottom();
        } else if (eventName === "card") {
          if (data.action_id) state.activePendingActionIds.push(data.action_id);
          renderActionCard(turn.cardsContainer, data);
        } else if (eventName === "cancelled") {
          setLiveStatus(turn.liveStatus, "");
          if (data.mission_control) renderMissionControlCard(turn.contentDiv.parentElement, data.mission_control, turn.cardsContainer);
        } else if (eventName === "suggestions") {
          renderSuggestions(data.items || []);
        } else if (eventName === "error") {
          setLiveStatus(turn.liveStatus, "");
          turn.contentDiv.innerHTML = `<p style="color:var(--red);"><strong>Notice:</strong> ${escapeHtml(data.message)}</p>`;
          if (data.recoverable && data.fallback_model) {
            const retryBtn = document.createElement("button");
            retryBtn.className = "btn-teal-sm";
            retryBtn.style.marginTop = "6px";
            retryBtn.textContent = `Retry with Fallback (${data.fallback_model})`;
            retryBtn.addEventListener("click", () => {
              el.selModel.value = data.fallback_model;
              sendMessage(text);
            });
            turn.contentDiv.appendChild(retryBtn);
          }
        } else if (eventName === "done") {
          setLiveStatus(turn.liveStatus, "");
          const hasMcSteps = Boolean(data.mission_control && Array.isArray(data.mission_control.steps) && data.mission_control.steps.length > 0);
          if (hasMcSteps) {
            renderMissionControlCard(turn.contentDiv.parentElement, data.mission_control, turn.cardsContainer);
          }
          const sources = data.sources || [];
          if (sources.length > 0) {
            turn.sourcesDiv.classList.remove("hidden");
            turn.sourcesDiv.innerHTML = "<span class='muted'>Sources:</span>";
            sources.forEach((s) => {
              const a = document.createElement("a");
              a.className = "source-link";
              a.href = s.url;
              a.target = "_blank";
              a.rel = "noopener noreferrer";
              a.textContent = s.title || s.url;
              turn.sourcesDiv.appendChild(a);
            });
          }
          if (!accumulatedText.trim()) {
            turn.contentDiv.innerHTML = "<p class='muted'>Completed action card below.</p>";
          } else if ("speechSynthesis" in window) {
            turn.contentDiv.parentElement?.querySelector(".speak-btn")?.classList.remove("hidden");
          }
        }
      }
    }
  } catch (err) {
    setLiveStatus(turn.liveStatus, "");
    if (err.name === "AbortError") {
      if (!accumulatedText.trim()) {
        turn.contentDiv.innerHTML = "<p class='muted'>Stopped mid-run. Any pending approval cards can be cancelled; already-confirmed external sends cannot be undone.</p>";
      }
    } else {
      turn.contentDiv.innerHTML = `<p style="color:var(--red);"><strong>Connection / Request Error:</strong> ${escapeHtml(err.message)}</p>`;
    }
  } finally {
    el.miloAppRoot?.classList.remove("casting");
    state.streaming = false;
    state.abortController = null;
    state.attachedDocument = null;
    state.screenshotAttached = false;
    state.screenshotDataUrl = null;
    renderAttachmentChips();
    el.btnSend.disabled = false;
    el.btnSend.classList.remove("hidden");
    el.btnStop?.classList.add("hidden");
    scrollToBottom();
    refreshBackendStatus().catch(() => {});
  }
}

el.btnStop?.addEventListener("click", async () => {
  if (state.abortController) {
    state.abortController.abort();
  }
  const toCancel = [...(state.activePendingActionIds || [])];
  for (const aid of toCancel) {
    await apiFetch(`/api/v1/actions/${aid}/cancel`, { method: "POST" }).catch(() => {});
  }
});

// History & Settings Drawers
async function openHistoryDrawer() {
  el.drawerHistory.classList.remove("hidden");
  el.historyList.innerHTML = "<p class='muted'>Loading conversations...</p>";
  try {
    const resp = await apiFetch("/api/v1/conversations");
    const data = await resp.json();
    const list = data.conversations || [];
    if (list.length === 0) {
      el.historyList.innerHTML = "<p class='muted'>No saved conversations yet.</p>";
      return;
    }
    el.historyList.innerHTML = "";
    list.forEach((conv) => {
      const item = document.createElement("div");
      item.className = "history-item";
      item.innerHTML = `
        <div style="min-width:0;flex:1;">
          <div class="history-title">${escapeHtml(conv.title)}</div>
          <div class="history-meta">${conv.message_count || 0} messages</div>
        </div>
        <button class="icon-btn btn-del" title="Delete">🗑</button>
      `;
      item.addEventListener("click", async (e) => {
        if (e.target.closest(".btn-del")) {
          e.stopPropagation();
          await apiFetch(`/api/v1/conversations/${conv.id}`, { method: "DELETE" });
          if (state.conversationId === conv.id) startNewChat();
          openHistoryDrawer();
          return;
        }
        await loadConversation(conv.id);
        el.drawerHistory.classList.add("hidden");
      });
      el.historyList.appendChild(item);
    });
  } catch (err) {
    el.historyList.innerHTML = `<p style="color:var(--red);">${escapeHtml(err.message)}</p>`;
  }
}

async function loadConversation(convId) {
  const resp = await apiFetch(`/api/v1/conversations/${convId}`);
  if (!resp.ok) return;
  const data = await resp.json();
  state.conversationId = convId;

  // Clear feed except emptyState
  Array.from(el.chatFeed.children).forEach((child) => {
    if (child.id !== "emptyState") child.remove();
  });
  el.emptyState.classList.add("hidden");

  for (const msg of data.messages || []) {
    if (msg.role === "user") {
      appendUserMessage(msg.content);
    } else if (msg.role === "assistant") {
      const turn = createAssistantTurnContainer();
      turn.contentDiv.innerHTML = formatMarkdown(msg.content || "");
      (msg.cards || []).forEach((c) => renderActionCard(turn.cardsContainer, c));
      if (msg.sources && msg.sources.length > 0) {
        turn.sourcesDiv.classList.remove("hidden");
        turn.sourcesDiv.innerHTML = "<span class='muted'>Sources:</span>";
        msg.sources.forEach((s) => {
          const a = document.createElement("a");
          a.className = "source-link";
          a.href = s.url;
          a.target = "_blank";
          a.rel = "noopener noreferrer";
          a.textContent = s.title || s.url;
          turn.sourcesDiv.appendChild(a);
        });
      }
    }
  }
  scrollToBottom();
}

function startNewChat() {
  state.conversationId = null;
  Array.from(el.chatFeed.children).forEach((child) => {
    if (child.id !== "emptyState") child.remove();
  });
  el.emptyState.classList.remove("hidden");
  el.suggestionStrip.classList.add("hidden");
}

// Event Listeners
function openFullWebSurface(extraParams = {}) {
  if (state.capturedPage) syncLatestPageContext(state.capturedPage);
  const params = new URLSearchParams();
  if (RUNTIME_ENV !== "production" && state.apiToken) params.set("pair", state.apiToken);
  if (state.conversationId) params.set("cid", state.conversationId);
  if (state.capturedPage) params.set("attach", "1");
  Object.entries(extraParams).forEach(([k, v]) => params.set(k, v));
  const qs = params.toString();
  const url = `${BACKEND_BASE}/${qs ? "#" + qs : ""}`;
  if (chrome?.tabs?.create) {
    chrome.tabs.create({ url });
  } else {
    window.open(url, "_blank", "noopener,noreferrer");
  }
}

el.btnOpenWeb?.addEventListener("click", () => openFullWebSurface());
el.statusWill?.addEventListener("click", () => openFullWebSurface({ view: "rewards" }));
el.chatInput?.addEventListener("focus", () => el.miloAppRoot?.classList.add("casting"));
el.chatInput?.addEventListener("blur", () => { if (!state.streaming) el.miloAppRoot?.classList.remove("casting"); });
el.btnCapturePage?.addEventListener("click", captureActivePage);
el.btnScreenshot?.addEventListener("click", attachScreenshot);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    el.drawerHistory?.classList.add("hidden");
    el.drawerCapabilities?.classList.add("hidden");
    el.drawerSettings?.classList.add("hidden");
  }
});
el.chkAutoLens.addEventListener("change", renderAttachmentChips);

el.btnSend.addEventListener("click", () => sendMessage());

// Document / Resume / PDF / Image attachment handler
el.btnAttachDoc?.addEventListener("click", () => el.inpFileAttach?.click());
el.inpFileAttach?.addEventListener("change", async () => {
  const file = el.inpFileAttach.files?.[0];
  el.inpFileAttach.value = "";
  if (!file) return;
  try {
    const buf = await file.arrayBuffer();
    const bytes = new Uint8Array(buf);
    let binary = "";
    for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
    const contentBase64 = btoa(binary);
    const resp = await apiFetch("/api/v1/documents/extract", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, content_base64: contentBase64 })
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || "Upload failed");
    state.attachedDocument = data.document;
    renderAttachmentChips();
  } catch (err) {
    showBanner(`Could not read file: ${err.message}`, [{ label: "Dismiss", primary: false, onClick: hideBanner }], true);
  }
});

// Voice Input via Web Speech API (zero external audio upload)
let activeRecognition = null;
el.btnVoiceMic?.addEventListener("click", () => {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    showBanner("Web Speech API recognition is unavailable in this browser profile.", [{ label: "OK", primary: false, onClick: hideBanner }]);
    return;
  }
  if (activeRecognition) {
    activeRecognition.stop();
    return;
  }
  const rec = new SpeechRec();
  rec.lang = el.langSelect.value === "hi" ? "hi-IN" : "en-IN";
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  activeRecognition = rec;
  el.btnVoiceMic.classList.add("listening");

  rec.onresult = (event) => {
    const transcript = event.results?.[0]?.[0]?.transcript || "";
    if (transcript) {
      el.chatInput.value = (el.chatInput.value ? `${el.chatInput.value} ` : "") + transcript;
      el.chatInput.dispatchEvent(new Event("input"));
    }
  };
  rec.onerror = (ev) => {
    const errCode = ev.error || "permission denied";
    if (errCode === "not-allowed" || errCode === "service-not-allowed") {
      showBanner(
        "Microphone permission is blocked in this side panel. Grant access once in a dedicated tab, or type directly.",
        [
          {
            label: "Enable Mic Access",
            primary: true,
            onClick: () => {
              chrome.tabs?.create({ url: chrome.runtime.getURL("mic_setup.html") });
              hideBanner();
            }
          },
          { label: "Type Instead", primary: false, onClick: hideBanner }
        ]
      );
      return;
    }
    showBanner(`Voice input unavailable (${errCode}). You can type directly.`, [{ label: "Dismiss", primary: false, onClick: hideBanner }]);
  };
  rec.onend = () => {
    activeRecognition = null;
    el.btnVoiceMic.classList.remove("listening");
  };
  rec.start();
});
el.chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});
el.chatInput.addEventListener("input", () => {
  el.chatInput.style.height = "auto";
  el.chatInput.style.height = `${Math.min(el.chatInput.scrollHeight, 110)}px`;
});

document.querySelectorAll(".quick-card").forEach((card) => {
  card.addEventListener("click", async () => {
    if (card.dataset.capture === "true" && !state.capturedPage) {
      await captureActivePage();
    }
    sendMessage(card.dataset.prompt);
  });
});

async function openCapabilitiesDrawer() {
  el.drawerCapabilities?.classList.remove("hidden");
  if (!el.capabilitiesList) return;
  el.capabilitiesList.innerHTML = "<p class='muted'>Loading live capabilities...</p>";
  try {
    const resp = await apiFetch("/api/v1/capabilities");
    if (!resp.ok) throw new Error("Sign in or pair backend to view live capability status.");
    const data = await resp.json();
    const caps = data.capabilities || [];
    el.capabilitiesList.innerHTML = "";
    caps.forEach((cap) => {
      const card = document.createElement("div");
      card.className = "cap-card";
      const badgeCls =
        cap.status === "ready" || cap.status === "live"
          ? "pill-ok"
          : cap.status === "demo"
            ? "pill-demo"
            : "pill-muted";
      card.innerHTML = `
        <div class="cap-head">
          <span class="cap-name">${escapeHtml(cap.name)}</span>
          <span class="pill ${badgeCls}">${escapeHtml(cap.status)}</span>
        </div>
        <div class="cap-perm">${escapeHtml(cap.permission_level)}</div>
      `;
      if (cap.example_prompt) {
        card.addEventListener("click", () => {
          el.drawerCapabilities.classList.add("hidden");
          el.chatInput.value = cap.example_prompt;
          el.chatInput.focus();
        });
      }
      el.capabilitiesList.appendChild(card);
    });
  } catch (err) {
    el.capabilitiesList.innerHTML = `<p class="muted">${escapeHtml(err.message)}</p>`;
  }
}

el.btnNewChat.addEventListener("click", startNewChat);
el.btnCapabilities?.addEventListener("click", openCapabilitiesDrawer);
el.btnHistory.addEventListener("click", openHistoryDrawer);
el.btnSettings.addEventListener("click", () => {
  el.drawerSettings.classList.remove("hidden");
  refreshBackendStatus();
});

document.querySelectorAll(".close-drawer").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.getElementById(btn.dataset.target).classList.add("hidden");
  });
});

el.btnPairBackend.addEventListener("click", async () => {
  try {
    await pairWithBackend(el.inpManualToken.value.trim() || null);
    el.inpManualToken.value = "";
    await refreshBackendStatus();
  } catch (err) {
    el.setBackendNote.textContent = `Pair error: ${err.message}`;
  }
});

async function handleProdAuth(endpoint) {
  const email = (el.inpAuthEmail?.value || "").trim();
  const password = el.inpAuthPassword?.value || "";
  if (!email || password.length < 8) {
    el.setBackendNote.textContent = "Enter a valid email and password (min 8 chars).";
    return;
  }
  try {
    const resp = await fetch(`${BACKEND_BASE}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.detail || `Auth failed (${resp.status})`);
    await setStoredBearer(data.access_token);
    if (el.inpAuthPassword) el.inpAuthPassword.value = "";
    await refreshBackendStatus();
  } catch (err) {
    el.setBackendNote.textContent = `Auth error: ${err.message}`;
  }
}

el.btnAuthLogin?.addEventListener("click", () => handleProdAuth("/api/v1/auth/login"));
el.btnAuthRegister?.addEventListener("click", () => handleProdAuth("/api/v1/auth/register"));
el.btnAuthLogout?.addEventListener("click", async () => {
  await apiFetch("/api/v1/auth/logout", { method: "POST" }).catch(() => {});
  await setStoredBearer(null);
  startNewChat();
  await refreshBackendStatus();
});

el.btnDeleteAccount?.addEventListener("click", async () => {
  if (!window.confirm("Permanently delete your MILO account, chats, Gmail connection, exports, and saved memory?")) {
    return;
  }
  try {
    const resp = await apiFetch("/api/v1/account", { method: "DELETE" });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `Delete failed (${resp.status})`);
    }
    await setStoredBearer(null);
    startNewChat();
    await refreshBackendStatus();
  } catch (err) {
    el.setBackendNote.textContent = `Account delete error: ${err.message}`;
  }
});

el.btnSaveGroqKey.addEventListener("click", async () => {
  const key = el.inpGroqKey.value.trim();
  if (!key) return;
  await apiFetch("/api/v1/config/preferences", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ groq_api_key: key })
  });
  el.inpGroqKey.value = "";
  await refreshBackendStatus();
});

el.selModel.addEventListener("change", async () => {
  await apiFetch("/api/v1/config/preferences", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ active_model: el.selModel.value })
  });
});

el.langSelect.addEventListener("change", async () => {
  await apiFetch("/api/v1/config/preferences", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ preferred_language: el.langSelect.value })
  }).catch(() => {});
});

el.chkMailboxConsent.addEventListener("change", async () => {
  await apiFetch("/api/v1/config/preferences", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mailbox_ai_consent: el.chkMailboxConsent.checked })
  });
  await refreshBackendStatus();
});

el.chkDemoMode.addEventListener("change", async () => {
  await apiFetch("/api/v1/config/preferences", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ demo_mode: el.chkDemoMode.checked })
  });
  await refreshBackendStatus();
});

el.btnGmailConnect.addEventListener("click", async () => {
  try {
    const resp = await apiFetch("/api/v1/gmail/auth/start", { method: "POST" });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || "OAuth start failed");
    await chrome.runtime.sendMessage({ type: "OPEN_APPROVED_TAB", url: data.auth_url });
    el.setGmailNote.textContent = "Complete Google OAuth in the opened tab, then reopen Settings or wait 3s.";
    setTimeout(refreshBackendStatus, 4000);
  } catch (err) {
    el.setGmailNote.textContent = err.message;
  }
});

el.btnGmailDisconnect.addEventListener("click", async () => {
  await apiFetch("/api/v1/gmail/disconnect", { method: "POST" });
  await refreshBackendStatus();
});

// Initialize
refreshBackendStatus();
updateLensUI();
