// MILO Hackathon Edition — MV3 Background Service Worker

const APPROVED_NAVIGATION_DOMAINS = [
  "amazon.in",
  "amazon.com",
  "flipkart.com",
  "linkedin.com",
  "github.com",
  "scholar.google.com",
  "stackoverflow.com",
  "developer.mozilla.org",
  "docs.python.org",
  "wikipedia.org",
  "google.com",
  "accounts.google.com"
];

chrome.runtime.onInstalled.addListener(() => {
  if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
    chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
  }
});

// Notify side panel when the user switches tabs or navigates
function notifyTabChanged(tab) {
  chrome.runtime.sendMessage({
    type: "TAB_CHANGED",
    tab: tab
      ? {
          id: tab.id,
          url: tab.url || "",
          title: tab.title || ""
        }
      : null
  }).catch(() => {
    // Side panel might not be open; ignore silently
  });
}

chrome.tabs.onActivated.addListener(async ({ tabId }) => {
  try {
    const tab = await chrome.tabs.get(tabId);
    notifyTabChanged(tab);
  } catch {
    notifyTabChanged(null);
  }
});

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (tab.active && (changeInfo.status === "complete" || changeInfo.url || changeInfo.title)) {
    notifyTabChanged(tab);
  }
});

function isRestrictedUrl(url) {
  if (!url) return true;
  const lower = url.toLowerCase();
  return (
    lower.startsWith("chrome://") ||
    lower.startsWith("chrome-extension://") ||
    lower.startsWith("edge://") ||
    lower.startsWith("about:") ||
    lower.startsWith("view-source:") ||
    lower.includes("chromewebstore.google.com") ||
    lower.includes("chrome.google.com/webstore")
  );
}

function getOriginPattern(url) {
  try {
    const parsed = new URL(url);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      return `${parsed.origin}/*`;
    }
    return null;
  } catch {
    return null;
  }
}

function isApprovedUrl(url) {
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return false;
    const host = parsed.hostname.toLowerCase();
    return APPROVED_NAVIGATION_DOMAINS.some((d) => host === d || host.endsWith(`.${d}`));
  } catch {
    return false;
  }
}

// Executed inside the active web page ONLY after explicit user permission/capture
function domExtractPageContext() {
  const url = window.location.href;
  const title = document.title || "";
  const selection = (window.getSelection && window.getSelection().toString().trim()) || "";
  const metaDesc = document.querySelector('meta[name="description"]')?.getAttribute("content") || "";

  const headings = Array.from(document.querySelectorAll("h1, h2, h3"))
    .map((el) => (el.innerText || "").replace(/\s+/g, " ").trim())
    .filter((t) => t.length > 1 && t.length < 200)
    .slice(0, 20);

  // Detect page kind for smarter grounding
  const host = window.location.hostname.toLowerCase();
  let pageKind = "general";
  if (host.includes("linkedin.com") && url.includes("/jobs")) {
    pageKind = "linkedin_job";
  } else if (host.includes("amazon.") || host.includes("flipkart.")) {
    pageKind = "ecommerce_listing";
  } else if (host.includes("github.com")) {
    pageKind = "github_repo";
  }

  // Detect CAPTCHA / anti-bot gates honestly (NEVER bypass!)
  const bodySnippet = (document.body?.innerText || "").slice(0, 2500).toLowerCase();
  const captchaDetected = Boolean(
    document.querySelector("form[action*='validateCaptcha'], #captchacharacters, .g-recaptcha, iframe[src*='recaptcha'], iframe[src*='hcaptcha'], iframe[src*='turnstile']") ||
    /enter the characters you see below|type the characters you see|robot or human|verify you are human/i.test(bodySnippet)
  );

  // Extract visible structured items when on e-commerce / search pages (never fabricate!)
  const extractedItems = [];
  if (!captchaDetected && host.includes("amazon.")) {
    const cards = document.querySelectorAll('[data-component-type="s-search-result"]');
    cards.forEach((card) => {
      if (extractedItems.length >= 10) return;
      const titleEl = card.querySelector("h2 a span, h2 span");
      const priceWhole = card.querySelector(".a-price .a-price-whole")?.innerText?.trim() || "";
      const priceFrac = card.querySelector(".a-price .a-price-fraction")?.innerText?.trim() || "";
      const priceSymbol = card.querySelector(".a-price .a-price-symbol")?.innerText?.trim() || "₹";
      const ratingEl = card.querySelector(".a-icon-alt")?.innerText?.trim() || "";
      const linkEl = card.querySelector("h2 a, a.a-link-normal[href*='/dp/']");
      const itemTitle = titleEl?.innerText?.trim();
      const isSponsored = Boolean(
        card.querySelector(".puis-sponsored-label-text, [data-component-type='sp-sponsored-result']") ||
        /\bsponsored\b/i.test((card.innerText || "").slice(0, 120))
      );
      if (itemTitle) {
        const formattedPrice = priceWhole ? `${priceSymbol}${priceWhole}${priceFrac ? "." + priceFrac : ""}` : "";
        extractedItems.push({
          title: itemTitle,
          price: formattedPrice,
          rating: ratingEl,
          sponsored: isSponsored,
          url: linkEl ? linkEl.href : url
        });
      }
    });
  } else if (!captchaDetected && host.includes("flipkart.")) {
    const cards = document.querySelectorAll("[data-id]");
    cards.forEach((card) => {
      if (extractedItems.length >= 10) return;
      const titleEl = card.querySelector("a[title], div.KzDlHZ, a.wjcEIp");
      const priceEl = card.querySelector("div.Nx9bqj");
      const ratingEl = card.querySelector("div.XQDdHH");
      const linkEl = card.querySelector("a[href]");
      const itemTitle = (titleEl?.getAttribute("title") || titleEl?.innerText || "").trim();
      if (itemTitle) {
        extractedItems.push({
          title: itemTitle,
          price: priceEl?.innerText?.trim() || "",
          rating: ratingEl?.innerText?.trim() || "",
          url: linkEl ? linkEl.href : url
        });
      }
    });
  }

  // Capture readable visible text using Mozilla Readability when appropriate,
  // excluding hidden/script/style/password inputs
  let readableText = "";
  let articleByline = "";
  if (pageKind !== "ecommerce_listing" && typeof Readability === "function") {
    try {
      const cloned = document.cloneNode(true);
      const parsedArticle = new Readability(cloned).parse();
      if (parsedArticle && parsedArticle.textContent && parsedArticle.textContent.trim().length > 180) {
        readableText = parsedArticle.textContent.trim();
        articleByline = (parsedArticle.byline || "").trim();
      }
    } catch {
      readableText = "";
    }
  }

  const mainRoot =
    document.querySelector("main, article, [role='main'], .jobs-details, #dp-container") ||
    document.body;
  const rawText = readableText || (mainRoot ? mainRoot.innerText : "") || "";
  const visibleText = rawText
    .replace(/\n{3,}/g, "\n\n")
    .replace(/[ \t]{2,}/g, " ")
    .trim()
    .slice(0, 12000);

  // Safely inventory visible non-password, non-card form fields for optional Form Assist
  const formFields = [];
  const rawInputs = document.querySelectorAll("input, textarea, select");
  for (const el of rawInputs) {
    if (formFields.length >= 15) break;
    const type = (el.getAttribute("type") || el.tagName || "text").toLowerCase();
    const nameAttr = (el.getAttribute("name") || "").toLowerCase();
    const idAttr = el.id || "";
    const autoAttr = (el.getAttribute("autocomplete") || "").toLowerCase();
    if (["password", "hidden", "submit", "button", "file", "image"].includes(type)) continue;
    if (/password|cvv|cvc|card|cc-|ssn|secret|token/.test(`${nameAttr} ${idAttr} ${autoAttr}`)) continue;
    if (el.offsetParent === null) continue;
    let label = "";
    if (idAttr) {
      const lbl = document.querySelector(`label[for="${CSS.escape(idAttr)}"]`);
      if (lbl) label = lbl.innerText.trim();
    }
    if (!label) {
      label = el.getAttribute("aria-label") || el.getAttribute("placeholder") || el.getAttribute("name") || idAttr || "Field";
    }
    const selector = idAttr
      ? `#${CSS.escape(idAttr)}`
      : nameAttr
        ? `${el.tagName.toLowerCase()}[name="${CSS.escape(el.getAttribute("name"))}"]`
        : "";
    if (selector) {
      formFields.push({ selector, label: label.slice(0, 60), type });
    }
  }

  return {
    url,
    title,
    pageKind,
    captchaDetected,
    articleByline,
    usedReadability: Boolean(readableText),
    metaDescription: metaDesc.slice(0, 400),
    selectedText: selection.slice(0, 3000),
    headings,
    extractedItems,
    formFields,
    visibleText,
    capturedAt: new Date().toISOString()
  };
}

async function getActiveTab() {
  const tabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  return tabs[0] || null;
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  (async () => {
    if (message.type === "GET_ACTIVE_TAB_INFO") {
      const tab = await getActiveTab();
      if (!tab) {
        sendResponse({ ok: false, reason: "no_tab" });
        return;
      }
      sendResponse({
        ok: true,
        tab: {
          id: tab.id,
          url: tab.url || "",
          title: tab.title || "",
          restricted: isRestrictedUrl(tab.url || ""),
          originPattern: getOriginPattern(tab.url || "")
        }
      });
      return;
    }

    if (message.type === "CAPTURE_ACTIVE_TAB") {
      const tab = await getActiveTab();
      if (!tab || !tab.id) {
        sendResponse({ ok: false, reason: "no_tab", message: "No active browser tab found." });
        return;
      }
      if (isRestrictedUrl(tab.url || "")) {
        sendResponse({
          ok: false,
          reason: "restricted_page",
          url: tab.url || "",
          title: tab.title || "",
          message: "Chrome restricts extensions from reading internal chrome:// or Web Store pages."
        });
        return;
      }

      try {
        // Inject Mozilla Readability.js (Apache-2.0) for clean article/doc extraction
        await chrome.scripting.executeScript({
          target: { tabId: tab.id },
          files: ["vendor/Readability.js"]
        }).catch(() => {});
        const results = await chrome.scripting.executeScript({
          target: { tabId: tab.id },
          func: domExtractPageContext
        });
        const payload = results?.[0]?.result;
        if (!payload) {
          sendResponse({
            ok: false,
            reason: "empty_capture",
            message: "Page did not return readable DOM content yet. Try reloading the tab."
          });
          return;
        }
        sendResponse({ ok: true, page: payload });
      } catch (err) {
        const errMsg = String(err?.message || err || "");
        const originPattern = getOriginPattern(tab.url || "");
        sendResponse({
          ok: false,
          reason: "permission_needed",
          url: tab.url || "",
          title: tab.title || "",
          originPattern,
          message:
            "Page access permission expired or not yet granted for this tab. Click 'Grant Access to Site' or click the MILO toolbar icon.",
          detail: errMsg
        });
      }
      return;
    }

    if (message.type === "CAPTURE_SCREENSHOT") {
      try {
        const tab = await getActiveTab();
        if (!tab || isRestrictedUrl(tab.url || "")) {
          sendResponse({ ok: false, message: "Cannot capture restricted page." });
          return;
        }
        const dataUrl = await chrome.tabs.captureVisibleTab(tab.windowId, { format: "jpeg", quality: 70 });
        sendResponse({ ok: true, dataUrl, title: tab.title || "", url: tab.url || "" });
      } catch (err) {
        sendResponse({
          ok: false,
          message: "Screenshot capture requires active tab permission. Grant site access or click MILO icon first.",
          detail: String(err?.message || err)
        });
      }
      return;
    }

    if (message.type === "OPEN_APPROVED_TAB") {
      const targetUrl = message.url || "";
      if (!isApprovedUrl(targetUrl)) {
        sendResponse({ ok: false, message: "Blocked: URL is outside MILO's approved domain allowlist." });
        return;
      }
      const created = await chrome.tabs.create({ url: targetUrl, active: true });
      sendResponse({ ok: true, tabId: created.id, url: targetUrl });
      return;
    }

    if (message.type === "OPEN_AND_COLLECT_APPROVED_SEARCH") {
      const targetUrl = message.url || "";
      if (!isApprovedUrl(targetUrl)) {
        sendResponse({ ok: false, message: "Blocked: URL is outside MILO's approved domain allowlist." });
        return;
      }
      const originPattern = getOriginPattern(targetUrl);
      const created = await chrome.tabs.create({ url: targetUrl, active: true });

      // Wait briefly for initial load completion (max 9s)
      await new Promise((resolve) => {
        let settled = false;
        const timer = setTimeout(() => {
          if (!settled) {
            settled = true;
            chrome.tabs.onUpdated.removeListener(onUpd);
            resolve();
          }
        }, 9000);
        function onUpd(tabId, info) {
          if (tabId === created.id && info.status === "complete") {
            if (!settled) {
              settled = true;
              clearTimeout(timer);
              chrome.tabs.onUpdated.removeListener(onUpd);
              resolve();
            }
          }
        }
        chrome.tabs.onUpdated.addListener(onUpd);
      });

      const hasPerm = originPattern
        ? await chrome.permissions.contains({ origins: [originPattern] }).catch(() => false)
        : false;
      if (!hasPerm) {
        sendResponse({
          ok: true,
          opened: true,
          needsPermission: true,
          originPattern,
          tabId: created.id,
          url: targetUrl
        });
        return;
      }

      try {
        const res = await chrome.scripting.executeScript({
          target: { tabId: created.id },
          func: domExtractPageContext
        });
        const page = res?.[0]?.result;
        sendResponse({ ok: true, opened: true, needsPermission: false, page, tabId: created.id });
      } catch (err) {
        sendResponse({
          ok: true,
          opened: true,
          needsPermission: true,
          originPattern,
          tabId: created.id,
          detail: String(err?.message || err)
        });
      }
      return;
    }

    if (message.type === "FILL_PERMITTED_FORM") {
      const tab = await getActiveTab();
      if (!tab || !tab.id || isRestrictedUrl(tab.url || "")) {
        sendResponse({ ok: false, message: "Active tab cannot be filled." });
        return;
      }
      const fields = Array.isArray(message.fields) ? message.fields.slice(0, 15) : [];
      try {
        const res = await chrome.scripting.executeScript({
          target: { tabId: tab.id },
          args: [fields],
          func: (items) => {
            let filled = 0;
            for (const f of items) {
              const el = document.querySelector(f.selector);
              if (!el) continue;
              const t = (el.getAttribute("type") || "").toLowerCase();
              if (t === "password" || t === "hidden") continue;
              el.focus();
              el.value = f.value;
              el.dispatchEvent(new Event("input", { bubbles: true }));
              el.dispatchEvent(new Event("change", { bubbles: true }));
              filled += 1;
            }
            return { filled };
          }
        });
        sendResponse({ ok: true, filled: res?.[0]?.result?.filled || 0 });
      } catch (err) {
        sendResponse({ ok: false, message: String(err?.message || err) });
      }
      return;
    }
  })();
  return true;
});
