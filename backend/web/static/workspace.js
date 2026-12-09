// MILO Sovereign Web Workspace — Connected to FastAPI & Edge/Chrome Extension Sync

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
  pendingActionIds: []
};

// Consume 1-click #pair= fragment handoff from Extension without touching HTTP logs
(function consumeHashPair() {
  const h = window.location.hash || "";
  if (h.startsWith("#pair=")) {
    const tok = decodeURIComponent(h.slice(6)).trim();
    if (tok) {
      state.apiToken = tok;
      localStorage.setItem("milo_web_local_token", tok);
    }
    history.replaceState(null, "", window.location.pathname + window.location.search);
  }
})();

const el = {
  tabWorkspace: document.getElementById("tabWorkspace"),
  tabSpec: document.getElementById("tabSpec"),
  viewWorkspace: document.getElementById("viewWorkspace"),
  viewSpec: document.getElementById("viewSpec"),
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
  quotaLabel: document.getElementById("quotaLabel"),
  quotaBarFill: document.getElementById("quotaBarFill"),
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
  modalSettings: document.getElementById("modalSettings"),
  btnCloseSettings: document.getElementById("btnCloseSettings"),
  setAuthNote: document.getElementById("setAuthNote"),
  localPairBox: document.getElementById("localPairBox"),
  inpLocalToken: document.getElementById("inpLocalToken"),
  btnPairLocal: document.getElementById("btnPairLocal"),
  prodAuthBox: document.getElementById("prodAuthBox"),
  inpLoginEmail: document.getElementById("inpLoginEmail"),
  inpLoginPass: document.getElementById("inpLoginPass"),
  btnSignIn: document.getElementById("btnSignIn"),
  btnRegister: document.getElementById("btnRegister"),
  btnSignOut: document.getElementById("btnSignOut"),
  selModel: document.getElementById("selModel"),
  setGmailNote: document.getElementById("setGmailNote"),
  btnGmailConnect: document.getElementById("btnGmailConnect"),
  btnGmailDisconnect: document.getElementById("btnGmailDisconnect"),
  chkMailConsent: document.getElementById("chkMailConsent"),
  chkDemoMode: document.getElementById("chkDemoMode")
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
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
  text = text.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  const lines = text.split("\n");
  const out = [];
  let inList = false;
  for (const line of lines) {
    const trimmed = line.trim();
    if (/^[-*]\s+/.test(trimmed)) {
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push(`<li>${trimmed.replace(/^[-*]\s+/, "")}</li>`);
    } else {
      if (inList) { out.push("</ul>"); inList = false; }
      if (/^#{1,3}\s+/.test(trimmed)) {
        out.push(`<p><strong>${trimmed.replace(/^#{1,3}\s+/, "")}</strong></p>`);
      } else if (trimmed) {
        out.push(`<p>${trimmed}</p>`);
      }
    }
  }
  if (inList) out.push("</ul>");
  return out.join("").replace(/@@BLK_(\d+)@@/g, (_m, i) => blocks[Number(i)] || "");
}

function apiFetch(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (state.bearerToken) headers["Authorization"] = `Bearer ${state.bearerToken}`;
  else if (state.apiToken) headers["X-MILO-Token"] = state.apiToken;
  return fetch(`${API_BASE}${path}`, { ...opts, headers });
}

function switchView(name) {
  const isWork = name === "workspace";
  el.tabWorkspace?.classList.toggle("active", isWork);
  el.tabSpec?.classList.toggle("active", !isWork);
  el.viewWorkspace?.classList.toggle("hidden", !isWork);
  el.viewSpec?.classList.toggle("hidden", isWork);
}

el.tabWorkspace?.addEventListener("click", () => switchView("workspace"));
el.tabSpec?.addEventListener("click", () => switchView("spec"));
el.btnToggleRail?.addEventListener("click", () => el.rail?.classList.toggle("open"));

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
          ? "Sign in with your MILO account to access conversations, Gmail workflows, and tab sync."
          : "Unlock local workspace with the token from backend/data/.milo_token, or click Open Web Workspace inside the MILO extension.";
      el.stageBanner?.classList.remove("hidden");
      return;
    }
    if (!cfgResp.ok) throw new Error("Backend status unavailable");
    const cfg = await cfgResp.json();
    state.config = cfg;
    state.online = true;
    el.stageBanner?.classList.add("hidden");
    el.statusDot.className = "dot ok";
    el.statusLabel.textContent = "Connected";

    if (cfg.preferences?.active_model && el.selModel) el.selModel.value = cfg.preferences.active_model;
    if (cfg.preferences?.preferred_language && el.langSelect) el.langSelect.value = cfg.preferences.preferred_language;

    const gmail = cfg.gmail || {};
    if (gmail.connected) {
      el.railGmailLabel.textContent = `Mail: ${gmail.email}`;
      el.setGmailNote.textContent = `Connected: ${gmail.email}`;
      el.btnGmailConnect?.classList.add("hidden");
      el.btnGmailDisconnect?.classList.remove("hidden");
    } else if (gmail.demo_mode) {
      el.railGmailLabel.textContent = "Mail: Demo Inbox";
      el.setGmailNote.textContent = "Demo Inbox active (synthetic threads).";
      el.btnGmailConnect?.classList.remove("hidden");
      el.btnGmailDisconnect?.classList.add("hidden");
    } else {
      el.railGmailLabel.textContent = "Mail: Disconnected";
      el.setGmailNote.textContent = gmail.oauth_configured
        ? "Ready to connect via Google OAuth 2.0."
        : "Google OAuth client secrets not configured.";
      el.btnGmailConnect?.classList.remove("hidden");
      el.btnGmailDisconnect?.classList.add("hidden");
    }
    if (el.chkMailConsent) el.chkMailConsent.checked = Boolean(gmail.mailbox_ai_consent);
    if (el.chkDemoMode) el.chkDemoMode.checked = Boolean(cfg.preferences?.demo_mode);

    const q = cfg.quota || {};
    const used = Number(q.user_day_requests || 0);
    const lim = Number(q.daily_request_limit || 800);
    const tokUsed = Number(q.user_day_tokens || 0);
    const tokLim = Number(q.daily_token_limit || 160000);
    if (el.quotaLabel) el.quotaLabel.textContent = `Daily usage: ${used}/${lim} req · ${tokUsed.toLocaleString()} tok`;
    if (el.quotaBarFill) el.quotaBarFill.style.width = `${Math.min(100, Math.round((tokUsed / Math.max(1, tokLim)) * 100))}%`;

    await Promise.all([refreshHistory(), refreshSyncedContext()]);
  } catch {
    state.online = false;
    el.statusDot.className = "dot err";
    el.statusLabel.textContent = "Offline";
  }
}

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
    el.syncTitle.textContent = "No tab synced yet";
    el.syncUrl.textContent = "Click + Page in Edge/Chrome or fetch a URL below";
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
      label: `Page: ${(state.syncedPage.title || state.syncedPage.url).slice(0, 32)}`,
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

  const liveLine = document.createElement("div");
  liveLine.className = "live-line hidden";
  liveLine.innerHTML = `<span class="pulse-dot"></span><span class="live-txt"></span>`;

  const body = document.createElement("div");
  body.className = "prose-body";
  body.innerHTML = "<span class='muted'>Thinking...</span>";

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

  box.appendChild(liveLine);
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
  return { wrap, box, liveLine, body, foot, sources, cards };
}

function setLiveLine(liveLine, txt) {
  if (!txt) {
    liveLine.classList.add("hidden");
    return;
  }
  liveLine.querySelector(".live-txt").textContent = txt;
  liveLine.classList.remove("hidden");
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
      <input class="sov-input fld-to" placeholder="To" value="${esc(card.to)}" />
      <input class="sov-input fld-sub" placeholder="Subject" value="${esc(card.subject)}" />
      <textarea class="sov-input fld-body" rows="5">${esc(card.body)}</textarea>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <button class="btn-sov-primary btn-send-mail">Confirm &amp; Send</button>
        <button class="btn-sov-ghost btn-draft-mail">Save Draft</button>
        <button class="btn-sov-ghost btn-cancel-mail">Cancel</button>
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
        ? `Draft saved (ID: ${res.draft_id}).`
        : `Sent cleanly (ID: ${res.message_id} · Hash: ${(res.payload_hash || "").slice(0, 12)}).`;
      div.querySelector(".btn-send-mail").disabled = !draftOnly;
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
          <button class="btn-sov-ghost btn-sum" style="padding:4px 9px;font-size:11.5px;">Summarize &amp; Deadlines</button>
          <button class="btn-sov-ghost btn-rep" style="padding:4px 9px;font-size:11.5px;">Draft Reply</button>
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
        <span class="card-title">${esc(card.site_name)} Search Ready</span>
        <span class="card-tag">${card.max_budget ? `${esc(card.currency || "INR")} ${card.max_budget}` : "SEARCH"}</span>
      </div>
      <div class="muted" style="font-size:12.5px;">Query: <code>${esc(card.query)}</code></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <a class="btn-sov-primary" href="${esc(card.url)}" target="_blank" rel="noopener noreferrer">Open ${esc(card.site_name)} ↗</a>
        <button class="btn-sov-ghost btn-sync-compare">Sync &amp; Compare Tab</button>
      </div>
      <div class="muted" style="font-size:11.5px;">Browse the opened tab, then click <strong>+ Page</strong> in the MILO extension or <strong>Sync &amp; Compare Tab</strong> here to extract listings.</div>
    `;
    div.querySelector(".btn-sync-compare").addEventListener("click", async () => {
      await refreshSyncedContext(true);
      if (state.syncedPage && state.syncedPage.extractedItems?.length > 0) {
        sendMessage(`Compare the synced ${card.site_name} items${card.max_budget ? ` under ${card.currency || "INR"} ${card.max_budget}` : ""} and pick the best value.`);
      } else {
        alert("No extracted listings synced yet. Click + Page on the opened shopping tab inside the MILO extension, then click Sync & Compare Tab.");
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
        <span class="card-title">Grounded Product Comparison</span>
        <span class="card-tag">${card.observed_count || (card.items || []).length} ITEMS</span>
      </div>
      ${card.recommendation?.title ? `<div style="font-size:12.5px;padding:8px 10px;background:var(--emerald-soft);border:1px solid var(--border-emerald);border-radius:5px;"><strong>Top Pick:</strong> ${esc(card.recommendation.title)} — ${esc(card.recommendation.reason || "")}</div>` : ""}
      <table class="comp-table"><thead><tr><th>Product</th><th>Price</th><th>Rating</th></tr></thead><tbody>${rows}</tbody></table>
    `;
  } else if (card.type === "daily_plan") {
    const items = (card.scheduled_blocks || []).map((b) => `
      <div class="email-item">
        <div style="display:flex;justify-content:space-between;"><strong>${esc(b.priority)} · ${esc(b.title)}</strong><span class="muted">${b.duration_minutes} min</span></div>
      </div>
    `).join("") || "<p class='muted'>No pending tasks scheduled.</p>";
    div.innerHTML = `<div class="card-head"><span class="card-title">Daily Execution Plan (${esc(card.date)})</span><span class="card-tag">${(card.scheduled_blocks || []).length} BLOCKS</span></div>${items}`;
  } else if (card.type === "calendar_event") {
    div.innerHTML = `
      <div class="card-head"><span class="card-title">${esc(card.title)}</span><span class="card-tag brass">CALENDAR</span></div>
      <div class="muted" style="font-size:12.5px;">${esc(card.start_iso || "")} (${card.duration_minutes || 30} min)</div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <a class="btn-sov-primary" href="${esc(card.google_calendar_url)}" target="_blank" rel="noopener noreferrer">Open Google Calendar ↗</a>
      </div>
    `;
  } else if (card.type === "document_ready") {
    div.innerHTML = `
      <div class="card-head"><span class="card-title">${esc(card.title || card.filename)}</span><span class="card-tag">${esc((card.format || "PDF").toUpperCase())}</span></div>
      <div><button class="btn-sov-primary btn-dl-doc">Download ${esc(card.filename)}</button></div>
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
        else if (evName === "status" && data.stage !== "fast_path") setLiveLine(turn.liveLine, data.label || "Working...");
        else if (evName === "tool_start") setLiveLine(turn.liveLine, `Running ${data.name.replace(/_/g, " ")}...`);
        else if (evName === "tool_result") setLiveLine(turn.liveLine, data.summary || "Processing...");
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
          setLiveLine(turn.liveLine, "");
          turn.body.innerHTML = `<p style="color:var(--red);">${esc(data.message)}</p>`;
        } else if (evName === "done") {
          setLiveLine(turn.liveLine, "");
          renderSources(turn.sources, data.sources || []);
          const steps = data.mission_control?.steps || [];
          if (steps.length > 0) {
            const det = document.createElement("details");
            det.className = "mc-details";
            const sec = typeof data.elapsed_ms === "number" ? ` · ${(data.elapsed_ms / 1000).toFixed(2)}s` : "";
            det.innerHTML = `<summary>Activity (${steps.length} step${steps.length > 1 ? "s" : ""}${sec})</summary>` +
              steps.map((s) => `<div>${s.ok ? "✓" : "!"} <strong>${esc(s.name)}</strong> — ${esc(s.summary)}</div>`).join("");
            turn.box.appendChild(det);
          }
          if (!acc.trim()) turn.body.innerHTML = "<p class='muted'>Action ready below.</p>";
          else if ("speechSynthesis" in window) turn.foot.classList.remove("hidden");
        }
      }
    }
  } catch (err) {
    setLiveLine(turn.liveLine, "");
    if (err.name !== "AbortError") {
      turn.body.innerHTML = `<p style="color:var(--red);">${esc(err.message)}</p>`;
    }
  } finally {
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

el.btnSend?.addEventListener("click", () => sendMessage());
el.chatInput?.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});
el.chatInput?.addEventListener("input", () => {
  el.chatInput.style.height = "auto";
  el.chatInput.style.height = Math.min(160, el.chatInput.scrollHeight) + "px";
});
el.btnStop?.addEventListener("click", async () => {
  state.abortCtrl?.abort();
  for (const aid of state.pendingActionIds) {
    await apiFetch(`/api/v1/actions/${aid}/cancel`, { method: "POST" }).catch(() => {});
  }
});

// Starter & Quick Rail triggers
document.querySelectorAll("[data-prompt]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const p = btn.dataset.prompt;
    if (btn.dataset.action === "upload") {
      el.inpFileUpload?.click();
      return;
    }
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
});

bootstrap();
