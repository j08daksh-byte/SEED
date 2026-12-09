// MILO // Latverian Sanctum Web Workspace — Connected to FastAPI & Extension Tab Sync

const API_BASE = window.location.origin.replace(/\/+$/, "");

const state = {
  apiToken: localStorage.getItem("milo_web_local_token") || null,
  bearerToken: localStorage.getItem("milo_web_bearer_token") || null,
  authMode: "local_token",
  online: false,
  config: null,
  conversationId: null,
  syncedPage: null,
  pageAttached: false,
  attachedDoc: null,
  streaming: false,
  abortCtrl: null,
  pendingActionIds: [],
  acquiredScore: Number(localStorage.getItem("milo_acquired_score") || 1000),
  spentXp: Number(localStorage.getItem("milo_spent_xp") || 0),
  bonusXp: Number(localStorage.getItem("milo_bonus_xp") || 0),
  claimedRewards: JSON.parse(localStorage.getItem("milo_claimed_rewards") || "[]"),
  initialView: "workspace",
  initialConvId: null,
  initialAttachPage: false,
  wheelAngle: 0,
  spinning: false
};

function getAvailableXp() {
  return Math.max(0, state.acquiredScore + state.bonusXp - state.spentXp);
}

// Consume 1-click #pair=, #cid=, #attach= and #rewards fragment handoffs from Extension
(function consumeHashPair() {
  const h = window.location.hash || "";
  if (h === "#rewards") {
    state.initialView = "rewards";
  } else if (h.length > 1) {
    const params = new URLSearchParams(h.slice(1));
    const tok = (params.get("pair") || "").trim();
    if (tok) {
      state.apiToken = tok;
      localStorage.setItem("milo_web_local_token", tok);
    }
    if (params.get("cid")) state.initialConvId = params.get("cid").trim();
    if (params.get("attach") === "1") state.initialAttachPage = true;
    if (params.get("view") === "rewards") state.initialView = "rewards";
  }
  if (h) {
    history.replaceState(null, "", window.location.pathname + window.location.search);
  }
})();

const el = {
  doomShell: document.getElementById("doomShell"),
  tabWorkspace: document.getElementById("tabWorkspace"),
  tabPermissions: document.getElementById("tabPermissions"),
  tabRewards: document.getElementById("tabRewards"),
  tabSpec: document.getElementById("tabSpec"),
  viewWorkspace: document.getElementById("viewWorkspace"),
  viewPermissions: document.getElementById("viewPermissions"),
  viewRewards: document.getElementById("viewRewards"),
  viewSpec: document.getElementById("viewSpec"),
  rewWalletXp: document.getElementById("rewWalletXp"),
  spinWheelSvg: document.getElementById("spinWheelSvg"),
  btnSpinWheel: document.getElementById("btnSpinWheel"),
  spinResultBox: document.getElementById("spinResultBox"),
  inpCalcXp: document.getElementById("inpCalcXp"),
  numCalcXp: document.getElementById("numCalcXp"),
  calcSummary: document.getElementById("calcSummary"),
  redeemCatalog: document.getElementById("redeemCatalog"),
  claimedVault: document.getElementById("claimedVault"),
  btnBackToChat: document.getElementById("btnBackToChat"),
  acquiredPill: document.getElementById("acquiredPill"),
  acquiredCount: document.getElementById("acquiredCount"),
  acquiredLeft: document.getElementById("acquiredLeft"),
  btnStatusChip: document.getElementById("btnStatusChip"),
  statusDot: document.getElementById("statusDot"),
  statusLabel: document.getElementById("statusLabel"),
  btnOpenSettings: document.getElementById("btnOpenSettings"),
  btnToggleRail: document.getElementById("btnToggleRail"),
  rail: document.getElementById("rail"),
  btnNewThread: document.getElementById("btnNewThread"),
  syncTitle: document.getElementById("syncTitle"),
  syncUrl: document.getElementById("syncUrl"),
  btnTogglePageAttach: document.getElementById("btnTogglePageAttach"),
  btnRefreshSync: document.getElementById("btnRefreshSync"),
  inpPublicUrl: document.getElementById("inpPublicUrl"),
  btnFetchUrl: document.getElementById("btnFetchUrl"),
  historyList: document.getElementById("historyList"),
  railGmailLabel: document.getElementById("railGmailLabel"),
  stageBanner: document.getElementById("stageBanner"),
  stageBannerText: document.getElementById("stageBannerText"),
  btnBannerUnlock: document.getElementById("btnBannerUnlock"),
  chatScroll: document.getElementById("chatScroll"),
  chatColumn: document.getElementById("chatColumn"),
  emptyHero: document.getElementById("emptyHero"),
  suggestRow: document.getElementById("suggestRow"),
  attachRow: document.getElementById("attachRow"),
  chatInput: document.getElementById("chatInput"),
  langSelect: document.getElementById("langSelect"),
  inpFileUpload: document.getElementById("inpFileUpload"),
  btnAttachFile: document.getElementById("btnAttachFile"),
  btnVoice: document.getElementById("btnVoice"),
  btnStop: document.getElementById("btnStop"),
  btnSend: document.getElementById("btnSend"),
  permActiveSite: document.getElementById("permActiveSite"),
  permFetchedList: document.getElementById("permFetchedList"),
  permMailMeta: document.getElementById("permMailMeta"),
  permEmailsList: document.getElementById("permEmailsList"),
  permAuditList: document.getElementById("permAuditList"),
  btnRevokeTabContext: document.getElementById("btnRevokeTabContext"),
  btnRefreshAudit: document.getElementById("btnRefreshAudit"),
  modalSettings: document.getElementById("modalSettings"),
  btnCloseSettings: document.getElementById("btnCloseSettings"),
  localPairBox: document.getElementById("localPairBox"),
  inpLocalToken: document.getElementById("inpLocalToken"),
  btnPairLocal: document.getElementById("btnPairLocal"),
  prodAuthBox: document.getElementById("prodAuthBox"),
  inpLoginEmail: document.getElementById("inpLoginEmail"),
  inpLoginPass: document.getElementById("inpLoginPass"),
  btnSignIn: document.getElementById("btnSignIn"),
  btnRegister: document.getElementById("btnRegister"),
  selModel: document.getElementById("selModel"),
  setGmailNote: document.getElementById("setGmailNote"),
  btnGmailConnect: document.getElementById("btnGmailConnect"),
  btnGmailDisconnect: document.getElementById("btnGmailDisconnect"),
  chkMailConsent: document.getElementById("chkMailConsent"),
  chkDemoMode: document.getElementById("chkDemoMode")
};

function syncXpDisplays() {
  const cur = getAvailableXp();
  if (el.acquiredCount) el.acquiredCount.textContent = cur.toLocaleString();
  if (el.rewWalletXp) el.rewWalletXp.textContent = `${cur.toLocaleString()} XP`;
  if (el.btnSpinWheel) el.btnSpinWheel.disabled = state.spinning || cur < 250;
}

window.addEventListener("DOMContentLoaded", () => {
  syncXpDisplays();
  if (state.initialView === "rewards") switchView("rewards");
});

function setCasting(active) {
  el.doomShell?.classList.toggle("casting", Boolean(active));
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function animateAcquired(targetVal) {
  const prevDisp = getAvailableXp();
  const nextEarned = Math.max(state.acquiredScore, Number(targetVal || state.acquiredScore));
  state.acquiredScore = nextEarned;
  localStorage.setItem("milo_acquired_score", String(nextEarned));
  const targetDisp = getAvailableXp();
  if (targetDisp === prevDisp) {
    syncXpDisplays();
    return;
  }
  el.acquiredPill?.classList.add("bump");
  setTimeout(() => el.acquiredPill?.classList.remove("bump"), 350);

  const steps = 12;
  let i = 0;
  const tick = () => {
    i += 1;
    const cur = Math.round(prevDisp + ((targetDisp - prevDisp) * i) / steps);
    if (el.acquiredCount) el.acquiredCount.textContent = cur.toLocaleString();
    if (el.rewWalletXp) el.rewWalletXp.textContent = `${cur.toLocaleString()} XP`;
    if (i < steps) requestAnimationFrame(tick);
    else syncXpDisplays();
  };
  requestAnimationFrame(tick);
}

function renderMd(raw) {
  const safe = esc(raw || "");
  const blocks = [];
  let text = safe.replace(/```([\s\S]*?)```/g, (_m, c) => {
    const idx = blocks.length;
    blocks.push(`<pre><code>${c.trim()}</code></pre>`);
    return `@@BLK_${idx}@@`;
  });
  text = text.replace(/`([^`]+)`/g, "<code>$1</code>");
  text = text.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  text = text.replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s.,!?:;)]|$)/g, "$1<em>$2</em>");
  text = text.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');

  const lines = text.split("\n");
  const out = [];
  let listType = null;
  let tableRows = [];

  const closeList = () => {
    if (listType) { out.push(`</${listType}>`); listType = null; }
  };
  const flushTable = () => {
    if (!tableRows.length) return;
    const rows = tableRows.filter((r) => !/^\|?[\s:-]+(?:\|[\s:-]+)+\|?$/.test(r.trim()));
    if (rows.length) {
      const parseCells = (r) => r.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
      const head = parseCells(rows[0]);
      const body = rows.slice(1);
      out.push(`<div class="md-table-wrap"><table class="md-table"><thead><tr>${head.map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>${body.map((r) => `<tr>${parseCells(r).map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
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
      out.push("<hr class='md-hr'/>");
    } else if (/^#{1,2}\s+/.test(trimmed)) {
      closeList();
      out.push(`<h3 class="md-h">${trimmed.replace(/^#{1,2}\s+/, "")}</h3>`);
    } else if (/^#{3,4}\s+/.test(trimmed)) {
      closeList();
      out.push(`<h4 class="md-h4">${trimmed.replace(/^#{3,4}\s+/, "")}</h4>`);
    } else if (/^&gt;\s+/.test(trimmed)) {
      closeList();
      out.push(`<blockquote class="md-quote">${trimmed.replace(/^&gt;\s+/, "")}</blockquote>`);
    } else if (/^[-*•]\s+/.test(trimmed)) {
      if (listType !== "ul") { closeList(); out.push("<ul>"); listType = "ul"; }
      out.push(`<li>${trimmed.replace(/^[-*•]\s+/, "")}</li>`);
    } else if (/^\d+[.)]\s+/.test(trimmed)) {
      if (listType !== "ol") { closeList(); out.push("<ol>"); listType = "ol"; }
      out.push(`<li>${trimmed.replace(/^\d+[.)]\s+/, "")}</li>`);
    } else {
      closeList();
      if (trimmed) out.push(`<p>${trimmed}</p>`);
    }
  }
  flushTable();
  closeList();
  return out.join("").replace(/@@BLK_(\d+)@@/g, (_m, i) => blocks[Number(i)] || "");
}

function apiFetch(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (state.bearerToken) headers["Authorization"] = `Bearer ${state.bearerToken}`;
  else if (state.apiToken) headers["X-MILO-Token"] = state.apiToken;
  return fetch(`${API_BASE}${path}`, { ...opts, headers });
}

function switchView(name) {
  el.tabWorkspace?.classList.toggle("active", name === "workspace");
  el.tabPermissions?.classList.toggle("active", name === "permissions");
  el.tabRewards?.classList.toggle("active", name === "rewards");
  el.tabSpec?.classList.toggle("active", name === "spec");
  el.viewWorkspace?.classList.toggle("hidden", name !== "workspace");
  el.viewPermissions?.classList.toggle("hidden", name !== "permissions");
  el.viewRewards?.classList.toggle("hidden", name !== "rewards");
  el.viewSpec?.classList.toggle("hidden", name !== "spec");
  if (name === "permissions") loadPermissionsView();
  if (name === "rewards") initRewardsView();
}

el.tabWorkspace?.addEventListener("click", () => switchView("workspace"));
el.tabPermissions?.addEventListener("click", () => switchView("permissions"));
el.tabRewards?.addEventListener("click", () => switchView("rewards"));
el.tabSpec?.addEventListener("click", () => switchView("spec"));
el.acquiredPill?.addEventListener("click", () => switchView("rewards"));
el.btnBackToChat?.addEventListener("click", () => switchView("workspace"));
el.btnToggleRail?.addEventListener("click", () => el.rail?.classList.toggle("collapsed"));

async function bootstrap() {
  try {
    const pResp = await fetch(`${API_BASE}/api/v1/auth/pairing-info`);
    const pInfo = await pResp.json();
    state.authMode = pInfo.auth_mode || "local_token";
    el.localPairBox?.classList.toggle("hidden", state.authMode === "bearer_user_session");
    el.prodAuthBox?.classList.toggle("hidden", state.authMode !== "bearer_user_session");

    const cfgResp = await apiFetch("/api/v1/config/status");
    if (cfgResp.status === 401) {
      state.online = false;
      el.statusDot.className = "dot warn";
      el.statusLabel.textContent = state.authMode === "bearer_user_session" ? "Sign In" : "Locked";
      el.stageBannerText.textContent =
        state.authMode === "bearer_user_session"
          ? "Sign in with your MILO account to unlock Sanctum controls."
          : "Unlock local Sanctum with backend/data/.milo_token or Extension ↗ handoff.";
      el.stageBanner?.classList.remove("hidden");
      return;
    }
    if (!cfgResp.ok) throw new Error("Backend status unavailable");
    const cfg = await cfgResp.json();
    state.config = cfg;
    state.online = true;
    el.stageBanner?.classList.add("hidden");
    el.statusDot.className = "dot ok";
    el.statusLabel.textContent = "Online";

    if (cfg.preferences?.active_model && el.selModel) el.selModel.value = cfg.preferences.active_model;
    if (cfg.preferences?.preferred_language && el.langSelect) el.langSelect.value = cfg.preferences.preferred_language;

    const gmail = cfg.gmail || {};
    if (gmail.connected) {
      el.railGmailLabel.textContent = `⛨ ${gmail.email}`;
      el.setGmailNote.textContent = `Connected: ${gmail.email}`;
      el.btnGmailConnect?.classList.add("hidden");
      el.btnGmailDisconnect?.classList.remove("hidden");
    } else if (gmail.demo_mode) {
      el.railGmailLabel.textContent = "⛨ Demo Inbox";
      el.setGmailNote.textContent = "Demo Inbox active (synthetic threads).";
      el.btnGmailConnect?.classList.remove("hidden");
      el.btnGmailDisconnect?.classList.add("hidden");
    } else {
      el.railGmailLabel.textContent = "⛨ Mail Disconnected";
      el.setGmailNote.textContent = gmail.oauth_configured
        ? "Ready to connect via Google OAuth 2.0."
        : "Google OAuth client secrets not configured.";
      el.btnGmailConnect?.classList.remove("hidden");
      el.btnGmailDisconnect?.classList.add("hidden");
    }
    if (el.chkMailConsent) el.chkMailConsent.checked = Boolean(gmail.mailbox_ai_consent);
    if (el.chkDemoMode) el.chkDemoMode.checked = Boolean(cfg.preferences?.demo_mode);

    updateQuotaBadge(cfg.quota || {});

    await Promise.all([refreshHistory(), refreshSyncedContext(state.initialAttachPage), syncAcquiredFromAudit()]);
    if (state.initialConvId) {
      await loadThread(state.initialConvId);
      state.initialConvId = null;
    }
  } catch {
    state.online = false;
    el.statusDot.className = "dot err";
    el.statusLabel.textContent = "Offline";
  }
}

function updateQuotaBadge(q) {
  const reqLim = Number(q?.max_rpd || q?.user_max_rpd || q?.daily_request_limit || 800);
  const reqUsed = Math.max(Number(q?.day_requests || 0), Number(q?.user_day_requests || 0));
  const tokLim = Number(q?.max_tpd || q?.user_max_tpd || q?.daily_token_limit || 160000);
  const tokUsed = Math.max(Number(q?.day_tokens || 0), Number(q?.user_day_tokens || 0));
  const remTok = Math.max(0, tokLim - tokUsed);
  const remReq = Math.max(0, reqLim - reqUsed);
  if (el.acquiredLeft) el.acquiredLeft.textContent = `${remTok.toLocaleString()}`;
  if (el.acquiredPill) {
    el.acquiredPill.title = `${remTok.toLocaleString()} / ${tokLim.toLocaleString()} daily tokens remaining (${tokUsed.toLocaleString()} used) · ${remReq} / ${reqLim} requests remaining`;
  }
}

async function loadPermissionsView() {
  if (!state.online) {
    el.permActiveSite.textContent = "Unlock workspace to view granted permissions & logs.";
    return;
  }
  el.permActiveSite.textContent = "Loading active permissions...";
  try {
    const resp = await apiFetch("/api/v1/audit/permissions");
    if (!resp.ok) throw new Error("Could not load permissions ledger");
    const data = await resp.json();

    if (typeof data.acquired_points === "number") {
      animateAcquired(Math.max(state.acquiredScore, data.acquired_points));
    }

    const act = data.active_synced_tab;
    el.permActiveSite.innerHTML = act && act.url
      ? `<div><strong>Active Sync:</strong> ${esc(act.title || act.url)}</div><div class="muted" style="font-family:var(--font-mono);font-size:11px;">${esc(act.url)}</div>`
      : "<span class='muted'>No active tab currently attached. Passive tracking is disabled.</span>";

    const fetched = data.fetched_sites || [];
    el.permFetchedList.innerHTML = fetched.length
      ? fetched.map((s) => `<div class="log-item"><div style="display:flex;justify-content:space-between;gap:8px;"><strong>${esc(s.title)}</strong><span style="color:var(--brass);">${esc(s.source)}</span></div><div class="muted" style="font-family:var(--font-mono);font-size:11px;word-break:break-all;">${esc(s.url)}</div></div>`).join("")
      : "<div class='muted' style='font-size:12px;'>No sites fetched in log yet.</div>";

    const g = data.gmail || {};
    el.permMailMeta.innerHTML = `
      <div><strong>Account:</strong> ${esc(g.email || (g.demo_mode ? "Demo Inbox" : "Not connected"))}</div>
      <div class="muted">Scope: <code>${esc((g.scopes || ["gmail.modify"]).join(", ") || "gmail.modify")}</code> · AI Summarization Consent: <strong>${g.mailbox_ai_consent ? "Enabled" : "Local Read-Only"}</strong></div>
    `;

    const emails = data.logged_emails || [];
    el.permEmailsList.innerHTML = "";
    if (!emails.length) {
      el.permEmailsList.innerHTML = "<div class='muted' style='font-size:12px;'>No logged mailbox threads available.</div>";
    } else {
      emails.forEach((m) => {
        const item = document.createElement("div");
        item.className = "log-item";
        item.innerHTML = `
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <strong>${esc(m.subject)}</strong>
            <button class="btn-doom-ghost btn-inspect-mail" style="padding:2px 8px;font-size:11px;">Inspect ▸</button>
          </div>
          <div class="muted" style="font-size:11px;">${esc(m.from)} ${m.unread ? "· Unread" : ""}</div>
        `;
        item.querySelector(".btn-inspect-mail").addEventListener("click", () => {
          switchView("workspace");
          sendMessage(`Read email ID "${m.id}" (subject: "${m.subject}") and summarize key points, deadlines, and action items.`);
        });
        el.permEmailsList.appendChild(item);
      });
    }

    const events = data.audit_events || [];
    el.permAuditList.innerHTML = events.length
      ? events.map((ev) => `<div class="log-item"><div style="display:flex;justify-content:space-between;"><strong style="color:var(--emerald-bright);">${esc(ev.event)}</strong><span class="muted" style="font-family:var(--font-mono);font-size:11px;">${esc((ev.at || "").slice(0, 19).replace("T", " "))}</span></div><div class="muted" style="font-family:var(--font-mono);font-size:11px;">${esc(JSON.stringify(ev.detail || {}))}</div></div>`).join("")
      : "<div class='muted' style='font-size:12px;'>No recorded security events yet.</div>";
  } catch (err) {
    el.permActiveSite.textContent = err.message;
  }
}

el.btnRefreshAudit?.addEventListener("click", loadPermissionsView);
el.btnRevokeTabContext?.addEventListener("click", async () => {
  await apiFetch("/api/v1/context/latest", { method: "DELETE" });
  state.syncedPage = null;
  state.pageAttached = false;
  renderSyncCard();
  renderAttachChips();
  loadPermissionsView();
});

async function refreshSyncedContext(attachIfPresent = false) {
  if (!state.online) return;
  try {
    const resp = await apiFetch("/api/v1/context/latest");
    if (!resp.ok) return;
    const data = await resp.json();
    state.syncedPage = data.context || null;
    if (attachIfPresent && state.syncedPage) state.pageAttached = true;
    renderSyncCard();
    renderAttachChips();
  } catch { /* silent */ }
}

function renderSyncCard() {
  if (!state.syncedPage || !state.syncedPage.url) {
    el.syncTitle.textContent = "No active tab synced";
    el.syncUrl.textContent = "";
    el.btnTogglePageAttach.disabled = true;
    el.btnTogglePageAttach.textContent = "Attach";
    return;
  }
  el.syncTitle.textContent = state.syncedPage.title || "Captured Tab";
  el.syncUrl.textContent = state.syncedPage.url;
  el.btnTogglePageAttach.disabled = false;
  el.btnTogglePageAttach.textContent = state.pageAttached ? "Attached ✓" : "Attach";
}

function renderAttachChips() {
  const chips = [];
  if (state.pageAttached && state.syncedPage) {
    chips.push({
      label: `Tab: ${(state.syncedPage.title || state.syncedPage.url).slice(0, 30)}`,
      onRemove: () => { state.pageAttached = false; renderSyncCard(); renderAttachChips(); }
    });
  }
  if (state.attachedDoc) {
    chips.push({
      label: `Doc: ${state.attachedDoc.filename.slice(0, 26)}`,
      onRemove: () => { state.attachedDoc = null; renderAttachChips(); }
    });
  }
  el.attachRow.innerHTML = "";
  el.attachRow.classList.toggle("hidden", chips.length === 0);
  chips.forEach((c) => {
    const s = document.createElement("span");
    s.className = "attach-chip";
    s.innerHTML = `<span>${esc(c.label)}</span>`;
    const b = document.createElement("button");
    b.className = "quiet-btn";
    b.style.color = "inherit";
    b.textContent = "✕";
    b.addEventListener("click", c.onRemove);
    s.appendChild(b);
    el.attachRow.appendChild(s);
  });
}

el.btnTogglePageAttach?.addEventListener("click", () => {
  if (!state.syncedPage) return;
  state.pageAttached = !state.pageAttached;
  renderSyncCard();
  renderAttachChips();
});

el.btnRefreshSync?.addEventListener("click", () => refreshSyncedContext(true));

el.btnFetchUrl?.addEventListener("click", async () => {
  const url = el.inpPublicUrl.value.trim();
  if (!url || !state.online) return;
  el.btnFetchUrl.disabled = true;
  el.btnFetchUrl.textContent = "...";
  try {
    const resp = await apiFetch("/api/v1/navigator/fetch-page", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url })
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || "Could not fetch URL");
    state.syncedPage = data.page;
    state.pageAttached = true;
    el.inpPublicUrl.value = "";
    renderSyncCard();
    renderAttachChips();
    animateAcquired(state.acquiredScore + 15);
  } catch (err) {
    alert(err.message);
  } finally {
    el.btnFetchUrl.disabled = false;
    el.btnFetchUrl.textContent = "Fetch";
  }
});

async function refreshHistory() {
  if (!state.online) return;
  const resp = await apiFetch("/api/v1/conversations");
  if (!resp.ok) return;
  const data = await resp.json();
  const list = data.conversations || [];
  el.historyList.innerHTML = "";
  if (list.length === 0) {
    el.historyList.innerHTML = `<div class="muted" style="font-size:12px;padding:6px;">No threads yet</div>`;
    return;
  }
  list.forEach((c) => {
    const row = document.createElement("div");
    row.className = `hist-row ${state.conversationId === c.id ? "active" : ""}`;
    row.innerHTML = `<span class="hist-row-title">${esc(c.title)}</span><button class="hist-del" title="Delete">✕</button>`;
    row.addEventListener("click", async (e) => {
      if (e.target.closest(".hist-del")) {
        e.stopPropagation();
        await apiFetch(`/api/v1/conversations/${c.id}`, { method: "DELETE" });
        if (state.conversationId === c.id) newThread();
        else refreshHistory();
        return;
      }
      await loadThread(c.id);
    });
    el.historyList.appendChild(row);
  });
}

function clearTurns() {
  Array.from(el.chatColumn.children).forEach((ch) => {
    if (ch.id !== "emptyHero") ch.remove();
  });
}

function newThread() {
  state.conversationId = null;
  clearTurns();
  el.emptyHero.classList.remove("hidden");
  el.suggestRow.classList.add("hidden");
  refreshHistory();
}

el.btnNewThread?.addEventListener("click", newThread);

async function loadThread(convId) {
  const resp = await apiFetch(`/api/v1/conversations/${convId}`);
  if (!resp.ok) return;
  const data = await resp.json();
  state.conversationId = convId;
  clearTurns();
  el.emptyHero.classList.add("hidden");
  for (const m of data.messages || []) {
    if (m.role === "user") appendUserMsg(m.content);
    else if (m.role === "assistant") {
      const turn = createAssistantTurn();
      turn.body.innerHTML = renderMd(m.content || "");
      (m.cards || []).forEach((c) => renderCard(turn.cards, c));
      renderSources(turn.sources, m.sources || []);
    }
  }
  refreshHistory();
  el.chatScroll.scrollTop = el.chatScroll.scrollHeight;
}

function appendUserMsg(text) {
  el.emptyHero.classList.add("hidden");
  const div = document.createElement("div");
  div.className = "msg-user";
  div.textContent = text;
  el.chatColumn.appendChild(div);
  el.chatScroll.scrollTop = el.chatScroll.scrollHeight;
}

function createAssistantTurn() {
  el.emptyHero.classList.add("hidden");
  const wrap = document.createElement("div");
  wrap.className = "turn-wrap";

  const box = document.createElement("div");
  box.className = "msg-assistant";

  const thinking = document.createElement("div");
  thinking.className = "doom-thinking hidden";
  thinking.innerHTML = `
    <svg class="thinking-seal" viewBox="0 0 24 24" fill="none">
      <circle cx="12" cy="12" r="10" stroke="rgba(201,166,107,0.45)" stroke-width="1.4" stroke-dasharray="4 3"/>
      <circle cx="12" cy="12" r="6" stroke="#18b87a" stroke-width="1.6" stroke-dasharray="14 6"/>
    </svg>
    <span class="thinking-txt">Channeling...</span>
  `;

  const body = document.createElement("div");
  body.className = "prose-body";
  body.innerHTML = "<span class='muted'>...</span>";

  const foot = document.createElement("div");
  foot.className = "msg-foot-actions hidden";
  const listenBtn = document.createElement("button");
  listenBtn.className = "quiet-btn";
  listenBtn.textContent = "Listen";
  listenBtn.addEventListener("click", () => {
    if (!("speechSynthesis" in window)) return;
    if (window.speechSynthesis.speaking) {
      window.speechSynthesis.cancel();
      listenBtn.textContent = "Listen";
      return;
    }
    const u = new SpeechSynthesisUtterance((body.innerText || "").trim());
    u.lang = el.langSelect.value === "hi" ? "hi-IN" : "en-IN";
    u.onend = () => { listenBtn.textContent = "Listen"; };
    listenBtn.textContent = "Stop";
    window.speechSynthesis.speak(u);
  });
  foot.appendChild(listenBtn);

  const sources = document.createElement("div");
  sources.className = "sources-bar hidden";

  box.appendChild(thinking);
  box.appendChild(body);
  box.appendChild(foot);
  box.appendChild(sources);
  wrap.appendChild(box);

  const cards = document.createElement("div");
  cards.style.display = "flex";
  cards.style.flexDirection = "column";
  cards.style.gap = "10px";
  wrap.appendChild(cards);

  el.chatColumn.appendChild(wrap);
  el.chatScroll.scrollTop = el.chatScroll.scrollHeight;
  return { wrap, box, thinking, body, foot, sources, cards };
}

function setThinking(thinkingEl, txt) {
  if (!txt) {
    thinkingEl.classList.add("hidden");
    return;
  }
  thinkingEl.querySelector(".thinking-txt").textContent = txt;
  thinkingEl.classList.remove("hidden");
}

function renderSources(container, list) {
  if (!list || list.length === 0) return;
  container.classList.remove("hidden");
  container.innerHTML = "<span class='muted'>Sources:</span>";
  list.forEach((s) => {
    const a = document.createElement("a");
    a.className = "source-pill";
    a.href = s.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.textContent = s.title || s.url;
    container.appendChild(a);
  });
}

function renderCard(container, card) {
  const div = document.createElement("div");
  div.className = "action-card";

  if (card.type === "email_confirm") {
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">${card.draft_saved ? "Saved Gmail Draft" : "Review Email Before Sending"}</span>
        <span class="card-tag ${card.is_demo ? "brass" : ""}">${card.is_demo ? "DEMO" : "LIVE GMAIL"}</span>
      </div>
      <input class="doom-input fld-to" placeholder="To" value="${esc(card.to)}" />
      <input class="doom-input fld-sub" placeholder="Subject" value="${esc(card.subject)}" />
      <textarea class="doom-input fld-body" rows="5">${esc(card.body)}</textarea>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <button class="btn-doom-primary btn-send-mail">Confirm &amp; Send</button>
        <button class="btn-doom-ghost btn-draft-mail">Save Draft</button>
        <button class="btn-doom-ghost btn-cancel-mail">Cancel</button>
      </div>
      <div class="muted card-msg hidden" style="font-size:12px;"></div>
    `;
    const msgEl = div.querySelector(".card-msg");
    const runConfirm = async (draftOnly) => {
      const resp = await apiFetch(`/api/v1/actions/${card.action_id}/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          to: div.querySelector(".fld-to").value.trim(),
          subject: div.querySelector(".fld-sub").value.trim(),
          body: div.querySelector(".fld-body").value,
          save_as_draft_only: draftOnly
        })
      });
      const res = await resp.json().catch(() => ({}));
      msgEl.classList.remove("hidden");
      if (!resp.ok) {
        msgEl.style.color = "var(--red)";
        msgEl.textContent = res.detail || "Action failed.";
        return;
      }
      msgEl.style.color = "var(--emerald-bright)";
      msgEl.textContent = draftOnly
        ? `Draft saved (${res.draft_id}).`
        : `Dispatched (${res.message_id} · ${(res.payload_hash || "").slice(0, 10)}).`;
      div.querySelector(".btn-send-mail").disabled = !draftOnly;
      animateAcquired(state.acquiredScore + 35);
    };
    div.querySelector(".btn-send-mail").addEventListener("click", () => runConfirm(false));
    div.querySelector(".btn-draft-mail").addEventListener("click", () => runConfirm(true));
    div.querySelector(".btn-cancel-mail").addEventListener("click", async () => {
      await apiFetch(`/api/v1/actions/${card.action_id}/cancel`, { method: "POST" });
      msgEl.textContent = "Cancelled.";
      msgEl.classList.remove("hidden");
    });
  } else if (card.type === "email_list") {
    div.innerHTML = `<div class="card-head"><span class="card-title">Inbox Threads</span><span class="card-tag ${card.is_demo ? "brass" : ""}">${card.is_demo ? "DEMO" : "LIVE GMAIL"}</span></div>`;
    (card.items || []).forEach((m) => {
      const row = document.createElement("div");
      row.className = "email-item";
      row.innerHTML = `
        <div style="font-weight:600;font-size:13px;">${esc(m.subject || "(No subject)")}</div>
        <div class="muted" style="font-size:11.5px;">${esc(m.from || "")}</div>
        <div style="font-size:12px;color:var(--text-muted);">${esc(m.snippet || "")}</div>
        <div style="display:flex;gap:6px;margin-top:4px;">
          <button class="btn-doom-ghost btn-sum" style="padding:3px 9px;font-size:11.5px;">Summarize &amp; Deadlines</button>
          <button class="btn-doom-ghost btn-rep" style="padding:3px 9px;font-size:11.5px;">Draft Reply</button>
        </div>
      `;
      row.querySelector(".btn-sum").addEventListener("click", () =>
        sendMessage(`Read email ID "${m.id}" (subject: "${m.subject}") and summarize key points, deadlines, and action items.`)
      );
      row.querySelector(".btn-rep").addEventListener("click", () =>
        sendMessage(`Read email ID "${m.id}" and prepare a polite, professional reply draft for my confirmation.`)
      );
      div.appendChild(row);
    });
  } else if (card.type === "navigator_open") {
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">${esc(card.site_name)} Search</span>
        <span class="card-tag brass">${card.max_budget ? `${esc(card.currency || "INR")} ${card.max_budget}` : "SEARCH"}</span>
      </div>
      <div class="muted" style="font-size:12.5px;">Query: <code>${esc(card.query)}</code></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <a class="btn-doom-primary" href="${esc(card.url)}" target="_blank" rel="noopener noreferrer">Open ${esc(card.site_name)} ↗</a>
        <button class="btn-doom-ghost btn-sync-compare">Sync &amp; Compare Tab</button>
      </div>
    `;
    div.querySelector(".btn-sync-compare").addEventListener("click", async () => {
      await refreshSyncedContext(true);
      if (state.syncedPage && state.syncedPage.extractedItems?.length > 0) {
        sendMessage(`Compare the synced ${card.site_name} items${card.max_budget ? ` under ${card.currency || "INR"} ${card.max_budget}` : ""} and pick the best value.`);
      } else {
        alert("No extracted listings synced yet. Click + Page inside MILO extension on the opened tab, then retry.");
      }
    });
  } else if (card.type === "comparison_table") {
    const rows = (card.items || []).map((it) => `
      <tr>
        <td>${it.url ? `<a href="${esc(it.url)}" target="_blank" rel="noopener noreferrer">${esc(it.title)}</a>` : esc(it.title)}</td>
        <td>${esc(it.price_text || "—")}</td>
        <td>${esc(it.rating_text || "—")}</td>
      </tr>
    `).join("");
    div.innerHTML = `
      <div class="card-head">
        <span class="card-title">Grounded Comparison</span>
        <span class="card-tag">${card.observed_count || (card.items || []).length} ITEMS</span>
      </div>
      ${card.recommendation?.title ? `<div style="font-size:12.5px;padding:8px 10px;background:var(--emerald-soft);border:1px solid rgba(24,184,122,0.35);border-radius:5px;"><strong>Top Pick:</strong> ${esc(card.recommendation.title)} — ${esc(card.recommendation.reason || "")}</div>` : ""}
      <table class="comp-table"><thead><tr><th>Product</th><th>Price</th><th>Rating</th></tr></thead><tbody>${rows}</tbody></table>
    `;
  } else if (card.type === "daily_plan") {
    const items = (card.scheduled_blocks || []).map((b) => `
      <div class="email-item"><div style="display:flex;justify-content:space-between;"><strong>${esc(b.priority)} · ${esc(b.title)}</strong><span class="muted">${b.duration_minutes} min</span></div></div>
    `).join("") || "<p class='muted'>No pending tasks scheduled.</p>";
    div.innerHTML = `<div class="card-head"><span class="card-title">Daily Plan (${esc(card.date)})</span><span class="card-tag">${(card.scheduled_blocks || []).length} BLOCKS</span></div>${items}`;
  } else if (card.type === "calendar_event") {
    div.innerHTML = `
      <div class="card-head"><span class="card-title">${esc(card.title)}</span><span class="card-tag brass">CALENDAR</span></div>
      <div class="muted" style="font-size:12.5px;">${esc(card.start_iso || "")} (${card.duration_minutes || 30} min)</div>
      <a class="btn-doom-primary" style="align-self:flex-start;" href="${esc(card.google_calendar_url)}" target="_blank" rel="noopener noreferrer">Open Google Calendar ↗</a>
    `;
  } else if (card.type === "document_ready") {
    div.innerHTML = `
      <div class="card-head"><span class="card-title">${esc(card.title || card.filename)}</span><span class="card-tag">${esc((card.format || "PDF").toUpperCase())}</span></div>
      <button class="btn-doom-primary btn-dl-doc" style="align-self:flex-start;">Download ${esc(card.filename)}</button>
    `;
    div.querySelector(".btn-dl-doc").addEventListener("click", async () => {
      const r = await apiFetch(card.download_url);
      const blob = await r.blob();
      const u = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = u;
      a.download = card.filename;
      a.click();
      setTimeout(() => URL.revokeObjectURL(u), 3000);
    });
  } else {
    div.innerHTML = `<div class="card-head"><span class="card-title">${esc(card.type)}</span></div>`;
  }
  container.appendChild(div);
}

async function sendMessage(overrideText = null) {
  const text = (overrideText ?? el.chatInput.value).trim();
  if (!text || state.streaming) return;
  if (!state.online) {
    el.modalSettings.classList.remove("hidden");
    return;
  }

  if (!overrideText) {
    el.chatInput.value = "";
    el.chatInput.style.height = "auto";
  }

  appendUserMsg(text);
  const turn = createAssistantTurn();
  state.streaming = true;
  state.abortCtrl = new AbortController();
  state.pendingActionIds = [];
  el.btnSend.classList.add("hidden");
  el.btnStop.classList.remove("hidden");
  el.suggestRow.classList.add("hidden");
  setThinking(turn.thinking, "Channeling...");
  setCasting(true);

  let acc = "";
  try {
    const resp = await apiFetch("/api/v1/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: state.abortCtrl.signal,
      body: JSON.stringify({
        conversation_id: state.conversationId,
        message: text,
        language_pref: el.langSelect.value,
        page_context: state.pageAttached ? state.syncedPage : null,
        attached_document: state.attachedDoc,
        model_override: el.selModel?.value || null
      })
    });
    if (!resp.ok) {
      const e = await resp.json().catch(() => ({}));
      throw new Error(e.detail || `HTTP ${resp.status}`);
    }
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const frames = buf.split("\n\n");
      buf = frames.pop() || "";
      for (const frame of frames) {
        let evName = "message";
        let dataRaw = "";
        for (const l of frame.split("\n")) {
          if (l.startsWith("event:")) evName = l.slice(6).trim();
          else if (l.startsWith("data:")) dataRaw += l.slice(5).trim();
        }
        if (!dataRaw) continue;
        let data;
        try { data = JSON.parse(dataRaw); } catch { continue; }
        if (evName === "session") state.conversationId = data.conversation_id;
        else if (evName === "status" && data.stage !== "fast_path") setThinking(turn.thinking, "Synthesizing...");
        else if (evName === "tool_start") setThinking(turn.thinking, `Invoking ${data.name.replace(/_/g, " ")}...`);
        else if (evName === "delta") {
          acc += data.text || "";
          turn.body.innerHTML = renderMd(acc);
          el.chatScroll.scrollTop = el.chatScroll.scrollHeight;
        } else if (evName === "card") {
          if (data.action_id) state.pendingActionIds.push(data.action_id);
          renderCard(turn.cards, data);
        } else if (evName === "suggestions") {
          const items = data.items || [];
          el.suggestRow.innerHTML = "";
          el.suggestRow.classList.toggle("hidden", items.length === 0);
          items.forEach((s) => {
            const b = document.createElement("button");
            b.className = "suggest-chip";
            b.textContent = s;
            b.addEventListener("click", () => sendMessage(s));
            el.suggestRow.appendChild(b);
          });
        } else if (evName === "error") {
          setThinking(turn.thinking, "");
          turn.body.innerHTML = `<p style="color:var(--red);">${esc(data.message)}</p>`;
        } else if (evName === "done") {
          setThinking(turn.thinking, "");
          renderSources(turn.sources, data.sources || []);
          const steps = data.mission_control?.steps || [];
          if (steps.length > 0) {
            const det = document.createElement("details");
            det.className = "mc-details";
            const sec = typeof data.elapsed_ms === "number" ? ` · ${(data.elapsed_ms / 1000).toFixed(2)}s` : "";
            det.innerHTML = `<summary>Ledger (${steps.length} step${steps.length > 1 ? "s" : ""}${sec})</summary>` +
              steps.map((s) => `<div>${s.ok ? "✓" : "!"} <strong>${esc(s.name)}</strong> — ${esc(s.summary)}</div>`).join("");
            turn.box.appendChild(det);
          }
          if (!acc.trim()) turn.body.innerHTML = "<p class='muted'>Action ready below.</p>";
          else if ("speechSynthesis" in window) turn.foot.classList.remove("hidden");

          // Increment Doom ACQUIRED telemetry counter smoothly + refresh remaining requests
          animateAcquired(state.acquiredScore + 25 + steps.length * 10);
          bootstrapQuotaSilent();
        }
      }
    }
  } catch (err) {
    setThinking(turn.thinking, "");
    if (err.name !== "AbortError") {
      turn.body.innerHTML = `<p style="color:var(--red);">${esc(err.message)}</p>`;
    }
  } finally {
    setCasting(false);
    state.streaming = false;
    state.abortCtrl = null;
    state.attachedDoc = null;
    renderAttachChips();
    el.btnSend.classList.remove("hidden");
    el.btnStop.classList.add("hidden");
    refreshHistory();
    el.chatScroll.scrollTop = el.chatScroll.scrollHeight;
  }
}

async function syncAcquiredFromAudit() {
  if (!state.online) return;
  try {
    const resp = await apiFetch("/api/v1/audit/permissions");
    if (!resp.ok) return;
    const data = await resp.json();
    if (typeof data.acquired_points === "number") {
      state.acquiredScore = data.acquired_points;
      localStorage.setItem("milo_acquired_score", String(data.acquired_points));
      syncXpDisplays();
    }
    if (data.quota) updateQuotaBadge({
      daily_token_limit: data.quota.daily_token_limit,
      user_day_tokens: data.quota.daily_token_limit - data.quota.remaining_tokens,
      daily_request_limit: data.quota.daily_request_limit,
      user_day_requests: data.quota.daily_request_limit - data.quota.remaining_requests
    });
  } catch { /* silent */ }
}

async function bootstrapQuotaSilent() {
  try {
    const r = await apiFetch("/api/v1/config/status");
    if (!r.ok) return;
    const cfg = await r.json();
    updateQuotaBadge(cfg.quota || {});
  } catch { /* silent */ }
}

el.chatInput?.addEventListener("focus", () => setCasting(true));
el.chatInput?.addEventListener("blur", () => { if (!state.streaming) setCasting(false); });

el.btnSend?.addEventListener("click", () => sendMessage());
el.chatInput?.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});
el.chatInput?.addEventListener("input", () => {
  el.chatInput.style.height = "auto";
  el.chatInput.style.height = Math.min(150, el.chatInput.scrollHeight) + "px";
});
el.btnStop?.addEventListener("click", async () => {
  state.abortCtrl?.abort();
  for (const aid of state.pendingActionIds) {
    await apiFetch(`/api/v1/actions/${aid}/cancel`, { method: "POST" }).catch(() => {});
  }
});

// Starter triggers
document.querySelectorAll("[data-prompt]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const p = btn.dataset.prompt;
    if (btn.dataset.sync === "true") await refreshSyncedContext(true);
    if (p) sendMessage(p);
  });
});

// File upload
el.btnAttachFile?.addEventListener("click", () => el.inpFileUpload?.click());
el.inpFileUpload?.addEventListener("change", async () => {
  const f = el.inpFileUpload.files?.[0];
  el.inpFileUpload.value = "";
  if (!f) return;
  const buf = await f.arrayBuffer();
  const bytes = new Uint8Array(buf);
  let bin = "";
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  const resp = await apiFetch("/api/v1/documents/extract", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ filename: f.name, content_base64: btoa(bin) })
  });
  const data = await resp.json();
  if (resp.ok && data.document) {
    state.attachedDoc = data.document;
    renderAttachChips();
  } else {
    alert(data.detail || "Document extract failed");
  }
});

// Voice Input
const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
el.btnVoice?.addEventListener("click", () => {
  if (!SpeechRec) return alert("Voice recognition is not supported in this browser.");
  if (recognition) { recognition.stop(); return; }
  recognition = new SpeechRec();
  recognition.lang = el.langSelect.value === "hi" ? "hi-IN" : "en-IN";
  recognition.interimResults = true;
  el.btnVoice.classList.add("listening");
  recognition.onresult = (ev) => {
    const txt = Array.from(ev.results).map((r) => r[0].transcript).join(" ");
    el.chatInput.value = txt;
  };
  recognition.onend = () => { recognition = null; el.btnVoice.classList.remove("listening"); };
  recognition.onerror = () => { recognition = null; el.btnVoice.classList.remove("listening"); };
  recognition.start();
});

// Settings & Auth Modal
[el.btnOpenSettings, el.btnStatusChip, el.btnBannerUnlock].forEach((b) =>
  b?.addEventListener("click", () => el.modalSettings.classList.remove("hidden"))
);
el.btnCloseSettings?.addEventListener("click", () => el.modalSettings.classList.add("hidden"));
el.modalSettings?.addEventListener("click", (e) => {
  if (e.target === el.modalSettings) el.modalSettings.classList.add("hidden");
});

el.btnPairLocal?.addEventListener("click", async () => {
  const tok = el.inpLocalToken.value.trim();
  if (!tok) return;
  const resp = await fetch(`${API_BASE}/api/v1/auth/pair`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ manual_token: tok })
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) return alert(data.detail || "Invalid token");
  state.apiToken = data.api_token;
  localStorage.setItem("milo_web_local_token", data.api_token);
  el.modalSettings.classList.add("hidden");
  bootstrap();

// === XP Rewards, Spin Wheel & Calculator Engine ===
const REWARD_WEDGES = [
  { id: "amz", brand: "Amazon India", offer: "15% Off (up to ₹300)", codePrefix: "MILO-AMZ", xpCost: 600, color: "#0b462e", desc: "Electronics & power accessories", steps: "Copy code and apply at Amazon checkout under Gift Cards & Promotional Codes." },
  { id: "swg", brand: "Swiggy / Zomato", offer: "₹150 Off Order", codePrefix: "MILO-SWG", xpCost: 400, color: "#151f1b", desc: "Orders above ₹399", steps: "Open Swiggy/Zomato -> Apply Promo -> Paste code before UPI payment." },
  { id: "ubr", brand: "Uber / BluSmart", offer: "20% Ride Discount", codePrefix: "MILO-RIDE", xpCost: 350, color: "#0c3525", desc: "Up to ₹120 off next 2 rides", steps: "Add voucher under Wallet -> Promotions inside the ride app." },
  { id: "crs", brand: "Coursera / Prep", offer: "30% Off Certificate", codePrefix: "MILO-LEARN", xpCost: 750, color: "#1a241f", desc: "AI & Tech Interview Tracks", steps: "Redeem on partner learning checkout to unlock 30% discount." },
  { id: "sbx", brand: "Starbucks", offer: "Free Tall Beverage", codePrefix: "MILO-CAFE", xpCost: 500, color: "#0a4c32", desc: "Any handcrafted tall drink", steps: "Show voucher code at counter or enter in Starbucks Rewards app." },
  { id: "bms", brand: "BookMyShow", offer: "₹200 Ticket Off", codePrefix: "MILO-BMS", xpCost: 450, color: "#141d19", desc: "Valid on 2+ movie/event tickets", steps: "Select Offer -> Gift Voucher -> Apply generated code on checkout." },
  { id: "not", brand: "Productivity Pro", offer: "1 Month Cloud Credit", codePrefix: "MILO-PRO", xpCost: 900, color: "#0e3b28", desc: "Notion / GitHub workspace perk", steps: "Paste sample redemption token in Billing -> Promo Credits." },
  { id: "bxp", brand: "Latverian Surge", offer: "+150 Bonus XP", codePrefix: "BONUS-XP", xpCost: 0, bonusXp: 150, color: "#282214", desc: "Instant XP Vault boost", steps: "Automatically credited directly into your available XP wallet." }
];

function makeSampleCode(prefix) {
  return `${prefix}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
}

function recordClaimedReward(item, sourceLabel) {
  if (item.bonusXp) {
    state.bonusXp += item.bonusXp;
    localStorage.setItem("milo_bonus_xp", String(state.bonusXp));
    syncXpDisplays();
    return { ...item, code: `+${item.bonusXp} XP Credited`, source: sourceLabel, at: new Date().toLocaleTimeString() };
  }
  const entry = {
    brand: item.brand,
    offer: item.offer,
    code: makeSampleCode(item.codePrefix),
    steps: item.steps,
    source: sourceLabel,
    at: new Date().toLocaleTimeString()
  };
  state.claimedRewards.unshift(entry);
  state.claimedRewards = state.claimedRewards.slice(0, 20);
  localStorage.setItem("milo_claimed_rewards", JSON.stringify(state.claimedRewards));
  renderClaimedVault();
  return entry;
}

function buildSpinWheelSvg() {
  if (!el.spinWheelSvg || el.spinWheelSvg.dataset.built === "1") return;
  el.spinWheelSvg.dataset.built = "1";
  const n = REWARD_WEDGES.length;
  const cx = 160;
  const cy = 160;
  const r = 154;
  let html = "";
  REWARD_WEDGES.forEach((w, idx) => {
    const a0 = ((idx * 360) / n - 90) * (Math.PI / 180);
    const a1 = (((idx + 1) * 360) / n - 90) * (Math.PI / 180);
    const x0 = cx + r * Math.cos(a0);
    const y0 = cy + r * Math.sin(a0);
    const x1 = cx + r * Math.cos(a1);
    const y1 = cy + r * Math.sin(a1);
    const midDeg = idx * (360 / n) + (180 / n) - 90;
    const shortLbl = w.brand.split(" ")[0];
    html += `<path d="M${cx},${cy} L${x0.toFixed(1)},${y0.toFixed(1)} A${r},${r} 0 0,1 ${x1.toFixed(1)},${y1.toFixed(1)} Z" fill="${w.color}" stroke="rgba(201,166,107,0.45)" stroke-width="1"/>`;
    html += `<g transform="translate(${cx},${cy}) rotate(${midDeg})"><text x="98" y="4" fill="#edf1ef" font-size="11" font-weight="600" text-anchor="middle" font-family="Inter,Segoe UI,sans-serif">${esc(shortLbl)}</text></g>`;
  });
  html += `<circle cx="${cx}" cy="${cy}" r="152" fill="none" stroke="rgba(201,166,107,0.65)" stroke-width="2"/>`;
  el.spinWheelSvg.innerHTML = html;
}

function updateXpCalculator(xpVal) {
  const xp = Math.max(0, Number(xpVal || 0));
  const spins = Math.floor(xp / 250);
  const directOptions = REWARD_WEDGES.filter((w) => w.xpCost > 0 && xp >= w.xpCost).length;
  const tier = xp >= 3000 ? "Doom Ascendant" : xp >= 1500 ? "Sovereign" : xp >= 600 ? "Adept" : "Initiate";
  if (el.calcSummary) {
    el.calcSummary.innerHTML = `
      <div class="calc-stat"><div class="calc-stat-val">${spins}</div><div class="calc-stat-lbl">Wheel Spins (250 XP)</div></div>
      <div class="calc-stat"><div class="calc-stat-val">${directOptions}/${REWARD_WEDGES.filter((w) => w.xpCost > 0).length}</div><div class="calc-stat-lbl">Perks Unlockable</div></div>
      <div class="calc-stat"><div class="calc-stat-val" style="color:var(--brass-bright);font-size:13px;">${tier}</div><div class="calc-stat-lbl">Sanctum Rank</div></div>
    `;
  }
}

function renderRedeemCatalog() {
  if (!el.redeemCatalog) return;
  const curXp = getAvailableXp();
  el.redeemCatalog.innerHTML = "";
  REWARD_WEDGES.filter((w) => w.xpCost > 0).forEach((w) => {
    const canAfford = curXp >= w.xpCost;
    const card = document.createElement("div");
    card.className = "redeem-card";
    card.innerHTML = `
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
          <strong style="font-size:13px;">${esc(w.brand)}</strong>
          <span class="card-tag brass">${w.xpCost} XP</span>
        </div>
        <div style="color:var(--emerald-bright);font-weight:600;font-size:13px;margin-top:4px;">${esc(w.offer)}</div>
        <div class="muted" style="font-size:11.5px;margin-top:2px;">${esc(w.desc)}</div>
      </div>
      <button class="btn-doom-primary btn-direct-claim" ${canAfford ? "" : "disabled"} style="width:100%;padding:6px 10px;font-size:12px;">
        ${canAfford ? `Claim for ${w.xpCost} XP` : `Need ${w.xpCost - curXp} more XP`}
      </button>
    `;
    card.querySelector(".btn-direct-claim").addEventListener("click", () => {
      if (getAvailableXp() < w.xpCost) return;
      state.spentXp += w.xpCost;
      localStorage.setItem("milo_spent_xp", String(state.spentXp));
      const claimed = recordClaimedReward(w, "Direct Redeem");
      syncXpDisplays();
      renderRedeemCatalog();
      showRewardOutcome(claimed);
    });
    el.redeemCatalog.appendChild(card);
  });
}

function renderClaimedVault() {
  if (!el.claimedVault) return;
  if (!state.claimedRewards.length) {
    el.claimedVault.innerHTML = "<div class='muted' style='font-size:12px;'>No claimed coupons yet. Spin the wheel or redeem directly above!</div>";
    return;
  }
  el.claimedVault.innerHTML = "";
  state.claimedRewards.forEach((c) => {
    const row = document.createElement("div");
    row.className = "log-item";
    row.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <div><strong>${esc(c.brand)}</strong> · <span style="color:var(--emerald-bright);">${esc(c.offer)}</span> <span class="muted">(${esc(c.source)})</span></div>
        <div style="display:flex;align-items:center;gap:6px;">
          <code>${esc(c.code)}</code>
          <button class="btn-doom-ghost btn-copy-code" style="padding:2px 8px;font-size:11px;">Copy</button>
        </div>
      </div>
      <div class="muted" style="font-size:11px;margin-top:3px;">${esc(c.steps)}</div>
    `;
    row.querySelector(".btn-copy-code").addEventListener("click", (e) => {
      navigator.clipboard?.writeText(c.code);
      e.target.textContent = "Copied ✓";
      setTimeout(() => { e.target.textContent = "Copy"; }, 1400);
    });
    el.claimedVault.appendChild(row);
  });
}

function showRewardOutcome(entry) {
  if (!el.spinResultBox) return;
  el.spinResultBox.classList.remove("hidden");
  el.spinResultBox.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <strong>🎉 Unlocked: ${esc(entry.brand)} — ${esc(entry.offer)}</strong>
      <code>${esc(entry.code)}</code>
    </div>
    <div class="muted" style="font-size:11.5px;"><strong>Claim:</strong> ${esc(entry.steps)}</div>
  `;
}

function initRewardsView() {
  buildSpinWheelSvg();
  syncXpDisplays();
  const cur = getAvailableXp();
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, cur);
  if (el.numCalcXp) el.numCalcXp.value = cur;
  updateXpCalculator(cur);
  renderRedeemCatalog();
  renderClaimedVault();
}

el.inpCalcXp?.addEventListener("input", () => {
  if (el.numCalcXp) el.numCalcXp.value = el.inpCalcXp.value;
  updateXpCalculator(el.inpCalcXp.value);
});
el.numCalcXp?.addEventListener("input", () => {
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, Math.max(0, Number(el.numCalcXp.value || 0)));
  updateXpCalculator(el.numCalcXp.value);
});

el.btnSpinWheel?.addEventListener("click", () => {
  if (state.spinning || getAvailableXp() < 250) return;
  state.spinning = true;
  state.spentXp += 250;
  localStorage.setItem("milo_spent_xp", String(state.spentXp));
  syncXpDisplays();

  const winIdx = Math.floor(Math.random() * REWARD_WEDGES.length);
  const wedgeAngle = 360 / REWARD_WEDGES.length;
  // Pointer is at top (-90 deg in SVG coord == 0 deg visual top); align center of winIdx to top
  const targetMod = (360 - (winIdx * wedgeAngle + wedgeAngle / 2)) % 360;
  const curMod = state.wheelAngle % 360;
  const delta = (targetMod - curMod + 360) % 360;
  state.wheelAngle += 1800 + delta;
  if (el.spinWheelSvg) el.spinWheelSvg.style.transform = `rotate(${state.wheelAngle}deg)`;

  setTimeout(() => {
    state.spinning = false;
    const item = REWARD_WEDGES[winIdx];
    const claimed = recordClaimedReward(item, "Spin Wheel");
    syncXpDisplays();
    renderRedeemCatalog();
    showRewardOutcome(claimed);
    if (window.doomFxPulse) window.doomFxPulse(window.innerWidth / 2, window.innerHeight / 2);
  }, 4300);
});
});

async function handleProdAuth(endpoint) {
  const resp = await fetch(`${API_BASE}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: el.inpLoginEmail.value.trim(), password: el.inpLoginPass.value })
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) return alert(data.detail || "Auth failed");
  state.bearerToken = data.access_token;
  localStorage.setItem("milo_web_bearer_token", data.access_token);
  el.modalSettings.classList.add("hidden");
  bootstrap();

// === XP Rewards, Spin Wheel & Calculator Engine ===
const REWARD_WEDGES = [
  { id: "amz", brand: "Amazon India", offer: "15% Off (up to ₹300)", codePrefix: "MILO-AMZ", xpCost: 600, color: "#0b462e", desc: "Electronics & power accessories", steps: "Copy code and apply at Amazon checkout under Gift Cards & Promotional Codes." },
  { id: "swg", brand: "Swiggy / Zomato", offer: "₹150 Off Order", codePrefix: "MILO-SWG", xpCost: 400, color: "#151f1b", desc: "Orders above ₹399", steps: "Open Swiggy/Zomato -> Apply Promo -> Paste code before UPI payment." },
  { id: "ubr", brand: "Uber / BluSmart", offer: "20% Ride Discount", codePrefix: "MILO-RIDE", xpCost: 350, color: "#0c3525", desc: "Up to ₹120 off next 2 rides", steps: "Add voucher under Wallet -> Promotions inside the ride app." },
  { id: "crs", brand: "Coursera / Prep", offer: "30% Off Certificate", codePrefix: "MILO-LEARN", xpCost: 750, color: "#1a241f", desc: "AI & Tech Interview Tracks", steps: "Redeem on partner learning checkout to unlock 30% discount." },
  { id: "sbx", brand: "Starbucks", offer: "Free Tall Beverage", codePrefix: "MILO-CAFE", xpCost: 500, color: "#0a4c32", desc: "Any handcrafted tall drink", steps: "Show voucher code at counter or enter in Starbucks Rewards app." },
  { id: "bms", brand: "BookMyShow", offer: "₹200 Ticket Off", codePrefix: "MILO-BMS", xpCost: 450, color: "#141d19", desc: "Valid on 2+ movie/event tickets", steps: "Select Offer -> Gift Voucher -> Apply generated code on checkout." },
  { id: "not", brand: "Productivity Pro", offer: "1 Month Cloud Credit", codePrefix: "MILO-PRO", xpCost: 900, color: "#0e3b28", desc: "Notion / GitHub workspace perk", steps: "Paste sample redemption token in Billing -> Promo Credits." },
  { id: "bxp", brand: "Latverian Surge", offer: "+150 Bonus XP", codePrefix: "BONUS-XP", xpCost: 0, bonusXp: 150, color: "#282214", desc: "Instant XP Vault boost", steps: "Automatically credited directly into your available XP wallet." }
];

function makeSampleCode(prefix) {
  return `${prefix}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
}

function recordClaimedReward(item, sourceLabel) {
  if (item.bonusXp) {
    state.bonusXp += item.bonusXp;
    localStorage.setItem("milo_bonus_xp", String(state.bonusXp));
    syncXpDisplays();
    return { ...item, code: `+${item.bonusXp} XP Credited`, source: sourceLabel, at: new Date().toLocaleTimeString() };
  }
  const entry = {
    brand: item.brand,
    offer: item.offer,
    code: makeSampleCode(item.codePrefix),
    steps: item.steps,
    source: sourceLabel,
    at: new Date().toLocaleTimeString()
  };
  state.claimedRewards.unshift(entry);
  state.claimedRewards = state.claimedRewards.slice(0, 20);
  localStorage.setItem("milo_claimed_rewards", JSON.stringify(state.claimedRewards));
  renderClaimedVault();
  return entry;
}

function buildSpinWheelSvg() {
  if (!el.spinWheelSvg || el.spinWheelSvg.dataset.built === "1") return;
  el.spinWheelSvg.dataset.built = "1";
  const n = REWARD_WEDGES.length;
  const cx = 160;
  const cy = 160;
  const r = 154;
  let html = "";
  REWARD_WEDGES.forEach((w, idx) => {
    const a0 = ((idx * 360) / n - 90) * (Math.PI / 180);
    const a1 = (((idx + 1) * 360) / n - 90) * (Math.PI / 180);
    const x0 = cx + r * Math.cos(a0);
    const y0 = cy + r * Math.sin(a0);
    const x1 = cx + r * Math.cos(a1);
    const y1 = cy + r * Math.sin(a1);
    const midDeg = idx * (360 / n) + (180 / n) - 90;
    const shortLbl = w.brand.split(" ")[0];
    html += `<path d="M${cx},${cy} L${x0.toFixed(1)},${y0.toFixed(1)} A${r},${r} 0 0,1 ${x1.toFixed(1)},${y1.toFixed(1)} Z" fill="${w.color}" stroke="rgba(201,166,107,0.45)" stroke-width="1"/>`;
    html += `<g transform="translate(${cx},${cy}) rotate(${midDeg})"><text x="98" y="4" fill="#edf1ef" font-size="11" font-weight="600" text-anchor="middle" font-family="Inter,Segoe UI,sans-serif">${esc(shortLbl)}</text></g>`;
  });
  html += `<circle cx="${cx}" cy="${cy}" r="152" fill="none" stroke="rgba(201,166,107,0.65)" stroke-width="2"/>`;
  el.spinWheelSvg.innerHTML = html;
}

function updateXpCalculator(xpVal) {
  const xp = Math.max(0, Number(xpVal || 0));
  const spins = Math.floor(xp / 250);
  const directOptions = REWARD_WEDGES.filter((w) => w.xpCost > 0 && xp >= w.xpCost).length;
  const tier = xp >= 3000 ? "Doom Ascendant" : xp >= 1500 ? "Sovereign" : xp >= 600 ? "Adept" : "Initiate";
  if (el.calcSummary) {
    el.calcSummary.innerHTML = `
      <div class="calc-stat"><div class="calc-stat-val">${spins}</div><div class="calc-stat-lbl">Wheel Spins (250 XP)</div></div>
      <div class="calc-stat"><div class="calc-stat-val">${directOptions}/${REWARD_WEDGES.filter((w) => w.xpCost > 0).length}</div><div class="calc-stat-lbl">Perks Unlockable</div></div>
      <div class="calc-stat"><div class="calc-stat-val" style="color:var(--brass-bright);font-size:13px;">${tier}</div><div class="calc-stat-lbl">Sanctum Rank</div></div>
    `;
  }
}

function renderRedeemCatalog() {
  if (!el.redeemCatalog) return;
  const curXp = getAvailableXp();
  el.redeemCatalog.innerHTML = "";
  REWARD_WEDGES.filter((w) => w.xpCost > 0).forEach((w) => {
    const canAfford = curXp >= w.xpCost;
    const card = document.createElement("div");
    card.className = "redeem-card";
    card.innerHTML = `
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
          <strong style="font-size:13px;">${esc(w.brand)}</strong>
          <span class="card-tag brass">${w.xpCost} XP</span>
        </div>
        <div style="color:var(--emerald-bright);font-weight:600;font-size:13px;margin-top:4px;">${esc(w.offer)}</div>
        <div class="muted" style="font-size:11.5px;margin-top:2px;">${esc(w.desc)}</div>
      </div>
      <button class="btn-doom-primary btn-direct-claim" ${canAfford ? "" : "disabled"} style="width:100%;padding:6px 10px;font-size:12px;">
        ${canAfford ? `Claim for ${w.xpCost} XP` : `Need ${w.xpCost - curXp} more XP`}
      </button>
    `;
    card.querySelector(".btn-direct-claim").addEventListener("click", () => {
      if (getAvailableXp() < w.xpCost) return;
      state.spentXp += w.xpCost;
      localStorage.setItem("milo_spent_xp", String(state.spentXp));
      const claimed = recordClaimedReward(w, "Direct Redeem");
      syncXpDisplays();
      renderRedeemCatalog();
      showRewardOutcome(claimed);
    });
    el.redeemCatalog.appendChild(card);
  });
}

function renderClaimedVault() {
  if (!el.claimedVault) return;
  if (!state.claimedRewards.length) {
    el.claimedVault.innerHTML = "<div class='muted' style='font-size:12px;'>No claimed coupons yet. Spin the wheel or redeem directly above!</div>";
    return;
  }
  el.claimedVault.innerHTML = "";
  state.claimedRewards.forEach((c) => {
    const row = document.createElement("div");
    row.className = "log-item";
    row.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <div><strong>${esc(c.brand)}</strong> · <span style="color:var(--emerald-bright);">${esc(c.offer)}</span> <span class="muted">(${esc(c.source)})</span></div>
        <div style="display:flex;align-items:center;gap:6px;">
          <code>${esc(c.code)}</code>
          <button class="btn-doom-ghost btn-copy-code" style="padding:2px 8px;font-size:11px;">Copy</button>
        </div>
      </div>
      <div class="muted" style="font-size:11px;margin-top:3px;">${esc(c.steps)}</div>
    `;
    row.querySelector(".btn-copy-code").addEventListener("click", (e) => {
      navigator.clipboard?.writeText(c.code);
      e.target.textContent = "Copied ✓";
      setTimeout(() => { e.target.textContent = "Copy"; }, 1400);
    });
    el.claimedVault.appendChild(row);
  });
}

function showRewardOutcome(entry) {
  if (!el.spinResultBox) return;
  el.spinResultBox.classList.remove("hidden");
  el.spinResultBox.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <strong>🎉 Unlocked: ${esc(entry.brand)} — ${esc(entry.offer)}</strong>
      <code>${esc(entry.code)}</code>
    </div>
    <div class="muted" style="font-size:11.5px;"><strong>Claim:</strong> ${esc(entry.steps)}</div>
  `;
}

function initRewardsView() {
  buildSpinWheelSvg();
  syncXpDisplays();
  const cur = getAvailableXp();
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, cur);
  if (el.numCalcXp) el.numCalcXp.value = cur;
  updateXpCalculator(cur);
  renderRedeemCatalog();
  renderClaimedVault();
}

el.inpCalcXp?.addEventListener("input", () => {
  if (el.numCalcXp) el.numCalcXp.value = el.inpCalcXp.value;
  updateXpCalculator(el.inpCalcXp.value);
});
el.numCalcXp?.addEventListener("input", () => {
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, Math.max(0, Number(el.numCalcXp.value || 0)));
  updateXpCalculator(el.numCalcXp.value);
});

el.btnSpinWheel?.addEventListener("click", () => {
  if (state.spinning || getAvailableXp() < 250) return;
  state.spinning = true;
  state.spentXp += 250;
  localStorage.setItem("milo_spent_xp", String(state.spentXp));
  syncXpDisplays();

  const winIdx = Math.floor(Math.random() * REWARD_WEDGES.length);
  const wedgeAngle = 360 / REWARD_WEDGES.length;
  // Pointer is at top (-90 deg in SVG coord == 0 deg visual top); align center of winIdx to top
  const targetMod = (360 - (winIdx * wedgeAngle + wedgeAngle / 2)) % 360;
  const curMod = state.wheelAngle % 360;
  const delta = (targetMod - curMod + 360) % 360;
  state.wheelAngle += 1800 + delta;
  if (el.spinWheelSvg) el.spinWheelSvg.style.transform = `rotate(${state.wheelAngle}deg)`;

  setTimeout(() => {
    state.spinning = false;
    const item = REWARD_WEDGES[winIdx];
    const claimed = recordClaimedReward(item, "Spin Wheel");
    syncXpDisplays();
    renderRedeemCatalog();
    showRewardOutcome(claimed);
    if (window.doomFxPulse) window.doomFxPulse(window.innerWidth / 2, window.innerHeight / 2);
  }, 4300);
});
}
el.btnSignIn?.addEventListener("click", () => handleProdAuth("/api/v1/auth/login"));
el.btnRegister?.addEventListener("click", () => handleProdAuth("/api/v1/auth/register"));

async function savePref(patch) {
  await apiFetch("/api/v1/config/preferences", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch)
  });
  bootstrap();

// === XP Rewards, Spin Wheel & Calculator Engine ===
const REWARD_WEDGES = [
  { id: "amz", brand: "Amazon India", offer: "15% Off (up to ₹300)", codePrefix: "MILO-AMZ", xpCost: 600, color: "#0b462e", desc: "Electronics & power accessories", steps: "Copy code and apply at Amazon checkout under Gift Cards & Promotional Codes." },
  { id: "swg", brand: "Swiggy / Zomato", offer: "₹150 Off Order", codePrefix: "MILO-SWG", xpCost: 400, color: "#151f1b", desc: "Orders above ₹399", steps: "Open Swiggy/Zomato -> Apply Promo -> Paste code before UPI payment." },
  { id: "ubr", brand: "Uber / BluSmart", offer: "20% Ride Discount", codePrefix: "MILO-RIDE", xpCost: 350, color: "#0c3525", desc: "Up to ₹120 off next 2 rides", steps: "Add voucher under Wallet -> Promotions inside the ride app." },
  { id: "crs", brand: "Coursera / Prep", offer: "30% Off Certificate", codePrefix: "MILO-LEARN", xpCost: 750, color: "#1a241f", desc: "AI & Tech Interview Tracks", steps: "Redeem on partner learning checkout to unlock 30% discount." },
  { id: "sbx", brand: "Starbucks", offer: "Free Tall Beverage", codePrefix: "MILO-CAFE", xpCost: 500, color: "#0a4c32", desc: "Any handcrafted tall drink", steps: "Show voucher code at counter or enter in Starbucks Rewards app." },
  { id: "bms", brand: "BookMyShow", offer: "₹200 Ticket Off", codePrefix: "MILO-BMS", xpCost: 450, color: "#141d19", desc: "Valid on 2+ movie/event tickets", steps: "Select Offer -> Gift Voucher -> Apply generated code on checkout." },
  { id: "not", brand: "Productivity Pro", offer: "1 Month Cloud Credit", codePrefix: "MILO-PRO", xpCost: 900, color: "#0e3b28", desc: "Notion / GitHub workspace perk", steps: "Paste sample redemption token in Billing -> Promo Credits." },
  { id: "bxp", brand: "Latverian Surge", offer: "+150 Bonus XP", codePrefix: "BONUS-XP", xpCost: 0, bonusXp: 150, color: "#282214", desc: "Instant XP Vault boost", steps: "Automatically credited directly into your available XP wallet." }
];

function makeSampleCode(prefix) {
  return `${prefix}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
}

function recordClaimedReward(item, sourceLabel) {
  if (item.bonusXp) {
    state.bonusXp += item.bonusXp;
    localStorage.setItem("milo_bonus_xp", String(state.bonusXp));
    syncXpDisplays();
    return { ...item, code: `+${item.bonusXp} XP Credited`, source: sourceLabel, at: new Date().toLocaleTimeString() };
  }
  const entry = {
    brand: item.brand,
    offer: item.offer,
    code: makeSampleCode(item.codePrefix),
    steps: item.steps,
    source: sourceLabel,
    at: new Date().toLocaleTimeString()
  };
  state.claimedRewards.unshift(entry);
  state.claimedRewards = state.claimedRewards.slice(0, 20);
  localStorage.setItem("milo_claimed_rewards", JSON.stringify(state.claimedRewards));
  renderClaimedVault();
  return entry;
}

function buildSpinWheelSvg() {
  if (!el.spinWheelSvg || el.spinWheelSvg.dataset.built === "1") return;
  el.spinWheelSvg.dataset.built = "1";
  const n = REWARD_WEDGES.length;
  const cx = 160;
  const cy = 160;
  const r = 154;
  let html = "";
  REWARD_WEDGES.forEach((w, idx) => {
    const a0 = ((idx * 360) / n - 90) * (Math.PI / 180);
    const a1 = (((idx + 1) * 360) / n - 90) * (Math.PI / 180);
    const x0 = cx + r * Math.cos(a0);
    const y0 = cy + r * Math.sin(a0);
    const x1 = cx + r * Math.cos(a1);
    const y1 = cy + r * Math.sin(a1);
    const midDeg = idx * (360 / n) + (180 / n) - 90;
    const shortLbl = w.brand.split(" ")[0];
    html += `<path d="M${cx},${cy} L${x0.toFixed(1)},${y0.toFixed(1)} A${r},${r} 0 0,1 ${x1.toFixed(1)},${y1.toFixed(1)} Z" fill="${w.color}" stroke="rgba(201,166,107,0.45)" stroke-width="1"/>`;
    html += `<g transform="translate(${cx},${cy}) rotate(${midDeg})"><text x="98" y="4" fill="#edf1ef" font-size="11" font-weight="600" text-anchor="middle" font-family="Inter,Segoe UI,sans-serif">${esc(shortLbl)}</text></g>`;
  });
  html += `<circle cx="${cx}" cy="${cy}" r="152" fill="none" stroke="rgba(201,166,107,0.65)" stroke-width="2"/>`;
  el.spinWheelSvg.innerHTML = html;
}

function updateXpCalculator(xpVal) {
  const xp = Math.max(0, Number(xpVal || 0));
  const spins = Math.floor(xp / 250);
  const directOptions = REWARD_WEDGES.filter((w) => w.xpCost > 0 && xp >= w.xpCost).length;
  const tier = xp >= 3000 ? "Doom Ascendant" : xp >= 1500 ? "Sovereign" : xp >= 600 ? "Adept" : "Initiate";
  if (el.calcSummary) {
    el.calcSummary.innerHTML = `
      <div class="calc-stat"><div class="calc-stat-val">${spins}</div><div class="calc-stat-lbl">Wheel Spins (250 XP)</div></div>
      <div class="calc-stat"><div class="calc-stat-val">${directOptions}/${REWARD_WEDGES.filter((w) => w.xpCost > 0).length}</div><div class="calc-stat-lbl">Perks Unlockable</div></div>
      <div class="calc-stat"><div class="calc-stat-val" style="color:var(--brass-bright);font-size:13px;">${tier}</div><div class="calc-stat-lbl">Sanctum Rank</div></div>
    `;
  }
}

function renderRedeemCatalog() {
  if (!el.redeemCatalog) return;
  const curXp = getAvailableXp();
  el.redeemCatalog.innerHTML = "";
  REWARD_WEDGES.filter((w) => w.xpCost > 0).forEach((w) => {
    const canAfford = curXp >= w.xpCost;
    const card = document.createElement("div");
    card.className = "redeem-card";
    card.innerHTML = `
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
          <strong style="font-size:13px;">${esc(w.brand)}</strong>
          <span class="card-tag brass">${w.xpCost} XP</span>
        </div>
        <div style="color:var(--emerald-bright);font-weight:600;font-size:13px;margin-top:4px;">${esc(w.offer)}</div>
        <div class="muted" style="font-size:11.5px;margin-top:2px;">${esc(w.desc)}</div>
      </div>
      <button class="btn-doom-primary btn-direct-claim" ${canAfford ? "" : "disabled"} style="width:100%;padding:6px 10px;font-size:12px;">
        ${canAfford ? `Claim for ${w.xpCost} XP` : `Need ${w.xpCost - curXp} more XP`}
      </button>
    `;
    card.querySelector(".btn-direct-claim").addEventListener("click", () => {
      if (getAvailableXp() < w.xpCost) return;
      state.spentXp += w.xpCost;
      localStorage.setItem("milo_spent_xp", String(state.spentXp));
      const claimed = recordClaimedReward(w, "Direct Redeem");
      syncXpDisplays();
      renderRedeemCatalog();
      showRewardOutcome(claimed);
    });
    el.redeemCatalog.appendChild(card);
  });
}

function renderClaimedVault() {
  if (!el.claimedVault) return;
  if (!state.claimedRewards.length) {
    el.claimedVault.innerHTML = "<div class='muted' style='font-size:12px;'>No claimed coupons yet. Spin the wheel or redeem directly above!</div>";
    return;
  }
  el.claimedVault.innerHTML = "";
  state.claimedRewards.forEach((c) => {
    const row = document.createElement("div");
    row.className = "log-item";
    row.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <div><strong>${esc(c.brand)}</strong> · <span style="color:var(--emerald-bright);">${esc(c.offer)}</span> <span class="muted">(${esc(c.source)})</span></div>
        <div style="display:flex;align-items:center;gap:6px;">
          <code>${esc(c.code)}</code>
          <button class="btn-doom-ghost btn-copy-code" style="padding:2px 8px;font-size:11px;">Copy</button>
        </div>
      </div>
      <div class="muted" style="font-size:11px;margin-top:3px;">${esc(c.steps)}</div>
    `;
    row.querySelector(".btn-copy-code").addEventListener("click", (e) => {
      navigator.clipboard?.writeText(c.code);
      e.target.textContent = "Copied ✓";
      setTimeout(() => { e.target.textContent = "Copy"; }, 1400);
    });
    el.claimedVault.appendChild(row);
  });
}

function showRewardOutcome(entry) {
  if (!el.spinResultBox) return;
  el.spinResultBox.classList.remove("hidden");
  el.spinResultBox.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <strong>🎉 Unlocked: ${esc(entry.brand)} — ${esc(entry.offer)}</strong>
      <code>${esc(entry.code)}</code>
    </div>
    <div class="muted" style="font-size:11.5px;"><strong>Claim:</strong> ${esc(entry.steps)}</div>
  `;
}

function initRewardsView() {
  buildSpinWheelSvg();
  syncXpDisplays();
  const cur = getAvailableXp();
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, cur);
  if (el.numCalcXp) el.numCalcXp.value = cur;
  updateXpCalculator(cur);
  renderRedeemCatalog();
  renderClaimedVault();
}

el.inpCalcXp?.addEventListener("input", () => {
  if (el.numCalcXp) el.numCalcXp.value = el.inpCalcXp.value;
  updateXpCalculator(el.inpCalcXp.value);
});
el.numCalcXp?.addEventListener("input", () => {
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, Math.max(0, Number(el.numCalcXp.value || 0)));
  updateXpCalculator(el.numCalcXp.value);
});

el.btnSpinWheel?.addEventListener("click", () => {
  if (state.spinning || getAvailableXp() < 250) return;
  state.spinning = true;
  state.spentXp += 250;
  localStorage.setItem("milo_spent_xp", String(state.spentXp));
  syncXpDisplays();

  const winIdx = Math.floor(Math.random() * REWARD_WEDGES.length);
  const wedgeAngle = 360 / REWARD_WEDGES.length;
  // Pointer is at top (-90 deg in SVG coord == 0 deg visual top); align center of winIdx to top
  const targetMod = (360 - (winIdx * wedgeAngle + wedgeAngle / 2)) % 360;
  const curMod = state.wheelAngle % 360;
  const delta = (targetMod - curMod + 360) % 360;
  state.wheelAngle += 1800 + delta;
  if (el.spinWheelSvg) el.spinWheelSvg.style.transform = `rotate(${state.wheelAngle}deg)`;

  setTimeout(() => {
    state.spinning = false;
    const item = REWARD_WEDGES[winIdx];
    const claimed = recordClaimedReward(item, "Spin Wheel");
    syncXpDisplays();
    renderRedeemCatalog();
    showRewardOutcome(claimed);
    if (window.doomFxPulse) window.doomFxPulse(window.innerWidth / 2, window.innerHeight / 2);
  }, 4300);
});
}
el.selModel?.addEventListener("change", () => savePref({ active_model: el.selModel.value }));
el.langSelect?.addEventListener("change", () => savePref({ preferred_language: el.langSelect.value }));
el.chkMailConsent?.addEventListener("change", () => savePref({ mailbox_ai_consent: el.chkMailConsent.checked }));
el.chkDemoMode?.addEventListener("change", () => savePref({ demo_mode: el.chkDemoMode.checked }));

el.btnGmailConnect?.addEventListener("click", async () => {
  const resp = await apiFetch("/api/v1/gmail/auth/start", { method: "POST" });
  const data = await resp.json().catch(() => ({}));
  if (resp.ok && data.auth_url) window.open(data.auth_url, "_blank", "noopener,noreferrer");
  else alert(data.detail || "Could not start Gmail OAuth.");
});
el.btnGmailDisconnect?.addEventListener("click", async () => {
  await apiFetch("/api/v1/gmail/disconnect", { method: "POST" });
  bootstrap();

// === XP Rewards, Spin Wheel & Calculator Engine ===
const REWARD_WEDGES = [
  { id: "amz", brand: "Amazon India", offer: "15% Off (up to ₹300)", codePrefix: "MILO-AMZ", xpCost: 600, color: "#0b462e", desc: "Electronics & power accessories", steps: "Copy code and apply at Amazon checkout under Gift Cards & Promotional Codes." },
  { id: "swg", brand: "Swiggy / Zomato", offer: "₹150 Off Order", codePrefix: "MILO-SWG", xpCost: 400, color: "#151f1b", desc: "Orders above ₹399", steps: "Open Swiggy/Zomato -> Apply Promo -> Paste code before UPI payment." },
  { id: "ubr", brand: "Uber / BluSmart", offer: "20% Ride Discount", codePrefix: "MILO-RIDE", xpCost: 350, color: "#0c3525", desc: "Up to ₹120 off next 2 rides", steps: "Add voucher under Wallet -> Promotions inside the ride app." },
  { id: "crs", brand: "Coursera / Prep", offer: "30% Off Certificate", codePrefix: "MILO-LEARN", xpCost: 750, color: "#1a241f", desc: "AI & Tech Interview Tracks", steps: "Redeem on partner learning checkout to unlock 30% discount." },
  { id: "sbx", brand: "Starbucks", offer: "Free Tall Beverage", codePrefix: "MILO-CAFE", xpCost: 500, color: "#0a4c32", desc: "Any handcrafted tall drink", steps: "Show voucher code at counter or enter in Starbucks Rewards app." },
  { id: "bms", brand: "BookMyShow", offer: "₹200 Ticket Off", codePrefix: "MILO-BMS", xpCost: 450, color: "#141d19", desc: "Valid on 2+ movie/event tickets", steps: "Select Offer -> Gift Voucher -> Apply generated code on checkout." },
  { id: "not", brand: "Productivity Pro", offer: "1 Month Cloud Credit", codePrefix: "MILO-PRO", xpCost: 900, color: "#0e3b28", desc: "Notion / GitHub workspace perk", steps: "Paste sample redemption token in Billing -> Promo Credits." },
  { id: "bxp", brand: "Latverian Surge", offer: "+150 Bonus XP", codePrefix: "BONUS-XP", xpCost: 0, bonusXp: 150, color: "#282214", desc: "Instant XP Vault boost", steps: "Automatically credited directly into your available XP wallet." }
];

function makeSampleCode(prefix) {
  return `${prefix}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
}

function recordClaimedReward(item, sourceLabel) {
  if (item.bonusXp) {
    state.bonusXp += item.bonusXp;
    localStorage.setItem("milo_bonus_xp", String(state.bonusXp));
    syncXpDisplays();
    return { ...item, code: `+${item.bonusXp} XP Credited`, source: sourceLabel, at: new Date().toLocaleTimeString() };
  }
  const entry = {
    brand: item.brand,
    offer: item.offer,
    code: makeSampleCode(item.codePrefix),
    steps: item.steps,
    source: sourceLabel,
    at: new Date().toLocaleTimeString()
  };
  state.claimedRewards.unshift(entry);
  state.claimedRewards = state.claimedRewards.slice(0, 20);
  localStorage.setItem("milo_claimed_rewards", JSON.stringify(state.claimedRewards));
  renderClaimedVault();
  return entry;
}

function buildSpinWheelSvg() {
  if (!el.spinWheelSvg || el.spinWheelSvg.dataset.built === "1") return;
  el.spinWheelSvg.dataset.built = "1";
  const n = REWARD_WEDGES.length;
  const cx = 160;
  const cy = 160;
  const r = 154;
  let html = "";
  REWARD_WEDGES.forEach((w, idx) => {
    const a0 = ((idx * 360) / n - 90) * (Math.PI / 180);
    const a1 = (((idx + 1) * 360) / n - 90) * (Math.PI / 180);
    const x0 = cx + r * Math.cos(a0);
    const y0 = cy + r * Math.sin(a0);
    const x1 = cx + r * Math.cos(a1);
    const y1 = cy + r * Math.sin(a1);
    const midDeg = idx * (360 / n) + (180 / n) - 90;
    const shortLbl = w.brand.split(" ")[0];
    html += `<path d="M${cx},${cy} L${x0.toFixed(1)},${y0.toFixed(1)} A${r},${r} 0 0,1 ${x1.toFixed(1)},${y1.toFixed(1)} Z" fill="${w.color}" stroke="rgba(201,166,107,0.45)" stroke-width="1"/>`;
    html += `<g transform="translate(${cx},${cy}) rotate(${midDeg})"><text x="98" y="4" fill="#edf1ef" font-size="11" font-weight="600" text-anchor="middle" font-family="Inter,Segoe UI,sans-serif">${esc(shortLbl)}</text></g>`;
  });
  html += `<circle cx="${cx}" cy="${cy}" r="152" fill="none" stroke="rgba(201,166,107,0.65)" stroke-width="2"/>`;
  el.spinWheelSvg.innerHTML = html;
}

function updateXpCalculator(xpVal) {
  const xp = Math.max(0, Number(xpVal || 0));
  const spins = Math.floor(xp / 250);
  const directOptions = REWARD_WEDGES.filter((w) => w.xpCost > 0 && xp >= w.xpCost).length;
  const tier = xp >= 3000 ? "Doom Ascendant" : xp >= 1500 ? "Sovereign" : xp >= 600 ? "Adept" : "Initiate";
  if (el.calcSummary) {
    el.calcSummary.innerHTML = `
      <div class="calc-stat"><div class="calc-stat-val">${spins}</div><div class="calc-stat-lbl">Wheel Spins (250 XP)</div></div>
      <div class="calc-stat"><div class="calc-stat-val">${directOptions}/${REWARD_WEDGES.filter((w) => w.xpCost > 0).length}</div><div class="calc-stat-lbl">Perks Unlockable</div></div>
      <div class="calc-stat"><div class="calc-stat-val" style="color:var(--brass-bright);font-size:13px;">${tier}</div><div class="calc-stat-lbl">Sanctum Rank</div></div>
    `;
  }
}

function renderRedeemCatalog() {
  if (!el.redeemCatalog) return;
  const curXp = getAvailableXp();
  el.redeemCatalog.innerHTML = "";
  REWARD_WEDGES.filter((w) => w.xpCost > 0).forEach((w) => {
    const canAfford = curXp >= w.xpCost;
    const card = document.createElement("div");
    card.className = "redeem-card";
    card.innerHTML = `
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
          <strong style="font-size:13px;">${esc(w.brand)}</strong>
          <span class="card-tag brass">${w.xpCost} XP</span>
        </div>
        <div style="color:var(--emerald-bright);font-weight:600;font-size:13px;margin-top:4px;">${esc(w.offer)}</div>
        <div class="muted" style="font-size:11.5px;margin-top:2px;">${esc(w.desc)}</div>
      </div>
      <button class="btn-doom-primary btn-direct-claim" ${canAfford ? "" : "disabled"} style="width:100%;padding:6px 10px;font-size:12px;">
        ${canAfford ? `Claim for ${w.xpCost} XP` : `Need ${w.xpCost - curXp} more XP`}
      </button>
    `;
    card.querySelector(".btn-direct-claim").addEventListener("click", () => {
      if (getAvailableXp() < w.xpCost) return;
      state.spentXp += w.xpCost;
      localStorage.setItem("milo_spent_xp", String(state.spentXp));
      const claimed = recordClaimedReward(w, "Direct Redeem");
      syncXpDisplays();
      renderRedeemCatalog();
      showRewardOutcome(claimed);
    });
    el.redeemCatalog.appendChild(card);
  });
}

function renderClaimedVault() {
  if (!el.claimedVault) return;
  if (!state.claimedRewards.length) {
    el.claimedVault.innerHTML = "<div class='muted' style='font-size:12px;'>No claimed coupons yet. Spin the wheel or redeem directly above!</div>";
    return;
  }
  el.claimedVault.innerHTML = "";
  state.claimedRewards.forEach((c) => {
    const row = document.createElement("div");
    row.className = "log-item";
    row.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <div><strong>${esc(c.brand)}</strong> · <span style="color:var(--emerald-bright);">${esc(c.offer)}</span> <span class="muted">(${esc(c.source)})</span></div>
        <div style="display:flex;align-items:center;gap:6px;">
          <code>${esc(c.code)}</code>
          <button class="btn-doom-ghost btn-copy-code" style="padding:2px 8px;font-size:11px;">Copy</button>
        </div>
      </div>
      <div class="muted" style="font-size:11px;margin-top:3px;">${esc(c.steps)}</div>
    `;
    row.querySelector(".btn-copy-code").addEventListener("click", (e) => {
      navigator.clipboard?.writeText(c.code);
      e.target.textContent = "Copied ✓";
      setTimeout(() => { e.target.textContent = "Copy"; }, 1400);
    });
    el.claimedVault.appendChild(row);
  });
}

function showRewardOutcome(entry) {
  if (!el.spinResultBox) return;
  el.spinResultBox.classList.remove("hidden");
  el.spinResultBox.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <strong>🎉 Unlocked: ${esc(entry.brand)} — ${esc(entry.offer)}</strong>
      <code>${esc(entry.code)}</code>
    </div>
    <div class="muted" style="font-size:11.5px;"><strong>Claim:</strong> ${esc(entry.steps)}</div>
  `;
}

function initRewardsView() {
  buildSpinWheelSvg();
  syncXpDisplays();
  const cur = getAvailableXp();
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, cur);
  if (el.numCalcXp) el.numCalcXp.value = cur;
  updateXpCalculator(cur);
  renderRedeemCatalog();
  renderClaimedVault();
}

el.inpCalcXp?.addEventListener("input", () => {
  if (el.numCalcXp) el.numCalcXp.value = el.inpCalcXp.value;
  updateXpCalculator(el.inpCalcXp.value);
});
el.numCalcXp?.addEventListener("input", () => {
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, Math.max(0, Number(el.numCalcXp.value || 0)));
  updateXpCalculator(el.numCalcXp.value);
});

el.btnSpinWheel?.addEventListener("click", () => {
  if (state.spinning || getAvailableXp() < 250) return;
  state.spinning = true;
  state.spentXp += 250;
  localStorage.setItem("milo_spent_xp", String(state.spentXp));
  syncXpDisplays();

  const winIdx = Math.floor(Math.random() * REWARD_WEDGES.length);
  const wedgeAngle = 360 / REWARD_WEDGES.length;
  // Pointer is at top (-90 deg in SVG coord == 0 deg visual top); align center of winIdx to top
  const targetMod = (360 - (winIdx * wedgeAngle + wedgeAngle / 2)) % 360;
  const curMod = state.wheelAngle % 360;
  const delta = (targetMod - curMod + 360) % 360;
  state.wheelAngle += 1800 + delta;
  if (el.spinWheelSvg) el.spinWheelSvg.style.transform = `rotate(${state.wheelAngle}deg)`;

  setTimeout(() => {
    state.spinning = false;
    const item = REWARD_WEDGES[winIdx];
    const claimed = recordClaimedReward(item, "Spin Wheel");
    syncXpDisplays();
    renderRedeemCatalog();
    showRewardOutcome(claimed);
    if (window.doomFxPulse) window.doomFxPulse(window.innerWidth / 2, window.innerHeight / 2);
  }, 4300);
});
});

bootstrap();

// === XP Rewards, Spin Wheel & Calculator Engine ===
const REWARD_WEDGES = [
  { id: "amz", brand: "Amazon India", offer: "15% Off (up to ₹300)", codePrefix: "MILO-AMZ", xpCost: 600, color: "#0b462e", desc: "Electronics & power accessories", steps: "Copy code and apply at Amazon checkout under Gift Cards & Promotional Codes." },
  { id: "swg", brand: "Swiggy / Zomato", offer: "₹150 Off Order", codePrefix: "MILO-SWG", xpCost: 400, color: "#151f1b", desc: "Orders above ₹399", steps: "Open Swiggy/Zomato -> Apply Promo -> Paste code before UPI payment." },
  { id: "ubr", brand: "Uber / BluSmart", offer: "20% Ride Discount", codePrefix: "MILO-RIDE", xpCost: 350, color: "#0c3525", desc: "Up to ₹120 off next 2 rides", steps: "Add voucher under Wallet -> Promotions inside the ride app." },
  { id: "crs", brand: "Coursera / Prep", offer: "30% Off Certificate", codePrefix: "MILO-LEARN", xpCost: 750, color: "#1a241f", desc: "AI & Tech Interview Tracks", steps: "Redeem on partner learning checkout to unlock 30% discount." },
  { id: "sbx", brand: "Starbucks", offer: "Free Tall Beverage", codePrefix: "MILO-CAFE", xpCost: 500, color: "#0a4c32", desc: "Any handcrafted tall drink", steps: "Show voucher code at counter or enter in Starbucks Rewards app." },
  { id: "bms", brand: "BookMyShow", offer: "₹200 Ticket Off", codePrefix: "MILO-BMS", xpCost: 450, color: "#141d19", desc: "Valid on 2+ movie/event tickets", steps: "Select Offer -> Gift Voucher -> Apply generated code on checkout." },
  { id: "not", brand: "Productivity Pro", offer: "1 Month Cloud Credit", codePrefix: "MILO-PRO", xpCost: 900, color: "#0e3b28", desc: "Notion / GitHub workspace perk", steps: "Paste sample redemption token in Billing -> Promo Credits." },
  { id: "bxp", brand: "Latverian Surge", offer: "+150 Bonus XP", codePrefix: "BONUS-XP", xpCost: 0, bonusXp: 150, color: "#282214", desc: "Instant XP Vault boost", steps: "Automatically credited directly into your available XP wallet." }
];

function makeSampleCode(prefix) {
  return `${prefix}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
}

function recordClaimedReward(item, sourceLabel) {
  if (item.bonusXp) {
    state.bonusXp += item.bonusXp;
    localStorage.setItem("milo_bonus_xp", String(state.bonusXp));
    syncXpDisplays();
    return { ...item, code: `+${item.bonusXp} XP Credited`, source: sourceLabel, at: new Date().toLocaleTimeString() };
  }
  const entry = {
    brand: item.brand,
    offer: item.offer,
    code: makeSampleCode(item.codePrefix),
    steps: item.steps,
    source: sourceLabel,
    at: new Date().toLocaleTimeString()
  };
  state.claimedRewards.unshift(entry);
  state.claimedRewards = state.claimedRewards.slice(0, 20);
  localStorage.setItem("milo_claimed_rewards", JSON.stringify(state.claimedRewards));
  renderClaimedVault();
  return entry;
}

function buildSpinWheelSvg() {
  if (!el.spinWheelSvg || el.spinWheelSvg.dataset.built === "1") return;
  el.spinWheelSvg.dataset.built = "1";
  const n = REWARD_WEDGES.length;
  const cx = 160;
  const cy = 160;
  const r = 154;
  let html = "";
  REWARD_WEDGES.forEach((w, idx) => {
    const a0 = ((idx * 360) / n - 90) * (Math.PI / 180);
    const a1 = (((idx + 1) * 360) / n - 90) * (Math.PI / 180);
    const x0 = cx + r * Math.cos(a0);
    const y0 = cy + r * Math.sin(a0);
    const x1 = cx + r * Math.cos(a1);
    const y1 = cy + r * Math.sin(a1);
    const midDeg = idx * (360 / n) + (180 / n) - 90;
    const shortLbl = w.brand.split(" ")[0];
    html += `<path d="M${cx},${cy} L${x0.toFixed(1)},${y0.toFixed(1)} A${r},${r} 0 0,1 ${x1.toFixed(1)},${y1.toFixed(1)} Z" fill="${w.color}" stroke="rgba(201,166,107,0.45)" stroke-width="1"/>`;
    html += `<g transform="translate(${cx},${cy}) rotate(${midDeg})"><text x="98" y="4" fill="#edf1ef" font-size="11" font-weight="600" text-anchor="middle" font-family="Inter,Segoe UI,sans-serif">${esc(shortLbl)}</text></g>`;
  });
  html += `<circle cx="${cx}" cy="${cy}" r="152" fill="none" stroke="rgba(201,166,107,0.65)" stroke-width="2"/>`;
  el.spinWheelSvg.innerHTML = html;
}

function updateXpCalculator(xpVal) {
  const xp = Math.max(0, Number(xpVal || 0));
  const spins = Math.floor(xp / 250);
  const directOptions = REWARD_WEDGES.filter((w) => w.xpCost > 0 && xp >= w.xpCost).length;
  const tier = xp >= 3000 ? "Doom Ascendant" : xp >= 1500 ? "Sovereign" : xp >= 600 ? "Adept" : "Initiate";
  if (el.calcSummary) {
    el.calcSummary.innerHTML = `
      <div class="calc-stat"><div class="calc-stat-val">${spins}</div><div class="calc-stat-lbl">Wheel Spins (250 XP)</div></div>
      <div class="calc-stat"><div class="calc-stat-val">${directOptions}/${REWARD_WEDGES.filter((w) => w.xpCost > 0).length}</div><div class="calc-stat-lbl">Perks Unlockable</div></div>
      <div class="calc-stat"><div class="calc-stat-val" style="color:var(--brass-bright);font-size:13px;">${tier}</div><div class="calc-stat-lbl">Sanctum Rank</div></div>
    `;
  }
}

function renderRedeemCatalog() {
  if (!el.redeemCatalog) return;
  const curXp = getAvailableXp();
  el.redeemCatalog.innerHTML = "";
  REWARD_WEDGES.filter((w) => w.xpCost > 0).forEach((w) => {
    const canAfford = curXp >= w.xpCost;
    const card = document.createElement("div");
    card.className = "redeem-card";
    card.innerHTML = `
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
          <strong style="font-size:13px;">${esc(w.brand)}</strong>
          <span class="card-tag brass">${w.xpCost} XP</span>
        </div>
        <div style="color:var(--emerald-bright);font-weight:600;font-size:13px;margin-top:4px;">${esc(w.offer)}</div>
        <div class="muted" style="font-size:11.5px;margin-top:2px;">${esc(w.desc)}</div>
      </div>
      <button class="btn-doom-primary btn-direct-claim" ${canAfford ? "" : "disabled"} style="width:100%;padding:6px 10px;font-size:12px;">
        ${canAfford ? `Claim for ${w.xpCost} XP` : `Need ${w.xpCost - curXp} more XP`}
      </button>
    `;
    card.querySelector(".btn-direct-claim").addEventListener("click", () => {
      if (getAvailableXp() < w.xpCost) return;
      state.spentXp += w.xpCost;
      localStorage.setItem("milo_spent_xp", String(state.spentXp));
      const claimed = recordClaimedReward(w, "Direct Redeem");
      syncXpDisplays();
      renderRedeemCatalog();
      showRewardOutcome(claimed);
    });
    el.redeemCatalog.appendChild(card);
  });
}

function renderClaimedVault() {
  if (!el.claimedVault) return;
  if (!state.claimedRewards.length) {
    el.claimedVault.innerHTML = "<div class='muted' style='font-size:12px;'>No claimed coupons yet. Spin the wheel or redeem directly above!</div>";
    return;
  }
  el.claimedVault.innerHTML = "";
  state.claimedRewards.forEach((c) => {
    const row = document.createElement("div");
    row.className = "log-item";
    row.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <div><strong>${esc(c.brand)}</strong> · <span style="color:var(--emerald-bright);">${esc(c.offer)}</span> <span class="muted">(${esc(c.source)})</span></div>
        <div style="display:flex;align-items:center;gap:6px;">
          <code>${esc(c.code)}</code>
          <button class="btn-doom-ghost btn-copy-code" style="padding:2px 8px;font-size:11px;">Copy</button>
        </div>
      </div>
      <div class="muted" style="font-size:11px;margin-top:3px;">${esc(c.steps)}</div>
    `;
    row.querySelector(".btn-copy-code").addEventListener("click", (e) => {
      navigator.clipboard?.writeText(c.code);
      e.target.textContent = "Copied ✓";
      setTimeout(() => { e.target.textContent = "Copy"; }, 1400);
    });
    el.claimedVault.appendChild(row);
  });
}

function showRewardOutcome(entry) {
  if (!el.spinResultBox) return;
  el.spinResultBox.classList.remove("hidden");
  el.spinResultBox.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <strong>🎉 Unlocked: ${esc(entry.brand)} — ${esc(entry.offer)}</strong>
      <code>${esc(entry.code)}</code>
    </div>
    <div class="muted" style="font-size:11.5px;"><strong>Claim:</strong> ${esc(entry.steps)}</div>
  `;
}

function initRewardsView() {
  buildSpinWheelSvg();
  syncXpDisplays();
  const cur = getAvailableXp();
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, cur);
  if (el.numCalcXp) el.numCalcXp.value = cur;
  updateXpCalculator(cur);
  renderRedeemCatalog();
  renderClaimedVault();
}

el.inpCalcXp?.addEventListener("input", () => {
  if (el.numCalcXp) el.numCalcXp.value = el.inpCalcXp.value;
  updateXpCalculator(el.inpCalcXp.value);
});
el.numCalcXp?.addEventListener("input", () => {
  if (el.inpCalcXp) el.inpCalcXp.value = Math.min(5000, Math.max(0, Number(el.numCalcXp.value || 0)));
  updateXpCalculator(el.numCalcXp.value);
});

el.btnSpinWheel?.addEventListener("click", () => {
  if (state.spinning || getAvailableXp() < 250) return;
  state.spinning = true;
  state.spentXp += 250;
  localStorage.setItem("milo_spent_xp", String(state.spentXp));
  syncXpDisplays();

  const winIdx = Math.floor(Math.random() * REWARD_WEDGES.length);
  const wedgeAngle = 360 / REWARD_WEDGES.length;
  // Pointer is at top (-90 deg in SVG coord == 0 deg visual top); align center of winIdx to top
  const targetMod = (360 - (winIdx * wedgeAngle + wedgeAngle / 2)) % 360;
  const curMod = state.wheelAngle % 360;
  const delta = (targetMod - curMod + 360) % 360;
  state.wheelAngle += 1800 + delta;
  if (el.spinWheelSvg) el.spinWheelSvg.style.transform = `rotate(${state.wheelAngle}deg)`;

  setTimeout(() => {
    state.spinning = false;
    const item = REWARD_WEDGES[winIdx];
    const claimed = recordClaimedReward(item, "Spin Wheel");
    syncXpDisplays();
    renderRedeemCatalog();
    showRewardOutcome(claimed);
    if (window.doomFxPulse) window.doomFxPulse(window.innerWidth / 2, window.innerHeight / 2);
  }, 4300);
});
