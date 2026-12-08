# MILO Hackathon Edition — Reuse & Attribution Manifest

This project follows a **reuse-first engineering policy**: proven original MILO capabilities and maintained open-source libraries are selectively adapted with explicit attribution, pinned dependency versions, and zero copied secrets or production runtime state.

---

## 1. Original MILO Capabilities Selectively Reused / Adapted

| Original MILO Module (`E:\MILO\dev_workspaces\_tmp_unified_dev`) | SEED Destination | Adaptation & Value |
|---|---|---|
| `core/council/free_provider_adapters.py` (`GroqFreeAdapter`, `ZeroSpendGuard`) | `backend/ai/groq_provider.py`, `backend/db.py` | Enforces `ALLOWED_FREE_MODELS` (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`), blocks enterprise-only models, disables blind SDK retries (`max_retries=0`), and tracks RPM/RPD/TPD ceilings in SQLite `quota_usage`. |
| `core/antigravity.py` (`CREDENTIAL_PATTERNS`, `sanitize_text`) | `backend/services/redactor.py`, `backend/services/prompt_guard.py` | Scrubs accidental API keys/tokens (`gsk_`, `sk-`, `AIza`, `ghp_`, `AKIA`, `milo_`, bearer tokens) before storage or LLM dispatch. |
| `core/context/memory_index.py` (`MemoryIndex`, `escape_retrieved_tags`) | `backend/services/contextual_memory.py` | Local SQLite FTS5 + BM25 contextual memory with SHA-256 deduplication and delimiter tag escaping for captured Lens pages and user notes. |
| `core/economy/context_compactor.py` (`ContextCompactor`) | `backend/services/context_compactor.py`, `backend/services/prompt_guard.py` | Normalizes whitespace and compacts oversized page text (40% head / 60% tail) to stay within free-tier TPM limits. |
| `core/economy/call_deduplicator.py` (`CallDeduplicator`) | `backend/services/call_deduplicator.py`, `backend/services/orchestrator.py` | Short-TTL SHA-256 deterministic cache for idempotent read-only tool lookups (`web_research_fetch`, `memory_search`, `task_daily_plan`). |
| `core/assistant/task_prioritizer.py`, `natural_language_parser.py`, `daily_schedule_optimizer.py` | `backend/services/planner_service.py` | EN/Hinglish priority/deadline task parser, Urgency/Importance/Readiness scoring, and conflict-free daily schedule respecting calendar reminders. |
| `core/control_room/chat_service.py` (`_SIMPLE_GREETING_RE`, `_HINGLISH_GREETING_MARKERS`) | `backend/services/orchestrator.py` | Zero-token deterministic English/Hindi/Hinglish greeting fast-path (`model_used: deterministic-local`). |
| `core/tools/unified_tool_broker.py` (`ToolPermissionLevel`, SHA-256 receipts) | `backend/services/orchestrator.py`, `backend/main.py` | Classifies tools (`READ_ONLY`, `SAFE_RESTRICTED_WRITE`, `CONSEQUENTIAL_MUTATION`) and records 64-char `receipt_sha256` digests on confirmed sends. |
| `core/control_room/voice.py` (`strip_markdown_for_speech`, Web Speech metadata) | `extension/sidepanel.js`, `extension/sidepanel.html` | Clean speech text sanitization + Chrome Web Speech API (`SpeechRecognition` mic input & `speechSynthesis` playback). |
| `core/operator/browser_tool.py` (URL & domain allowlist containment) | `backend/services/navigator_service.py`, `extension/background.js` | Enforces approved-domain allowlisting (`amazon.in`, `flipkart.com`, `linkedin.com`, `github.com`, etc.) with zero CAPTCHA/anti-bot bypass. |

---

## 2. External Open-Source Libraries & Reference Implementations

### Backend Python Packages (Pinned in `requirements.txt`)
| Package / Repo | Version | License | Role in SEED |
|---|---|---|---|
| `groq` (`github.com/groq/groq-python`) | `1.7.0` | Apache-2.0 | Official `AsyncGroq` SDK for streaming chat completions and structured tool calling. |
| `google-api-python-client` (`github.com/googleapis/google-api-python-client`) | `2.204.0` | Apache-2.0 | Official Gmail API v1 client for threads, messages, drafts, send, and labels. |
| `google-auth-oauthlib` / `google-auth-httplib2` | `1.5.0` / `0.4.4` | Apache-2.0 | Official Google OAuth 2.0 flow with PKCE & token refresh. |
| `fastapi` / `uvicorn` | `0.141.1` / `0.52.4` | MIT / BSD-3-Clause | Local loopback HTTP + SSE API server (`127.0.0.1:8788`). |
| `httpx` / `pydantic` / `python-dotenv` | `0.28.1` / `2.13.5` / `1.2.3` | BSD-3-Clause / MIT | HTTP testing/transport, schema validation, and `.env` loading. |
| `pillow` / `pytest` | `12.1.1` / `9.1.1` | HPND / MIT | Extension icon generation, image metadata checks, and automated verification suite. |
| `pypdf` (`github.com/py-pdf/pypdf`) | `7.3.1` | BSD-3-Clause | Pure-Python PDF text extraction for uploaded resumes, papers, and documents. |
| `reportlab` | `4.5.1` | BSD-3-Clause | Generates downloadable PDF briefing/interview-prep/research reports. |

### Extension Vendored Libraries (`extension/vendor/`)
| Library / Repo | Version | License | Role in SEED |
|---|---|---|---|
| `@mozilla/readability` (`github.com/mozilla/readability`) | `0.6.0` | Apache-2.0 | Injected into active tabs by MILO Lens to extract clean article/documentation text while stripping nav/chrome clutter. |
| `DOMPurify` (`github.com/cure53/DOMPurify`) | `3.2.4` | Apache-2.0 / MPL-2.0 | Sanitizes all rendered HTML/Markdown in the Chrome side panel to prevent DOM XSS. |

### Reference Implementations Evaluated
- `github.com/GoogleChrome/chrome-extensions-samples` (Apache-2.0): Referenced for Chrome MV3 `sidePanel.setPanelBehavior` and `activeTab` + `chrome.scripting.executeScript` patterns.
- `github.com/yongjunmun/Chrome-AI-Assistant`: Evaluated as a side-panel UX reference; MILO implements its own dark obsidian + teal UI, structured confirmation cards, and FastAPI SSE protocol.
- `github.com/microsoft/playwright` (Apache-2.0): Evaluated for browser automation; SEED uses native Chrome MV3 `chrome.tabs` / `chrome.scripting` + headless Chrome CLI for lighter footprint without bundling Playwright browser binaries.

---

## 3. Newly Developed SEED Hackathon Contributions
- Complete **Chrome Manifest V3 Side Panel Extension** (`extension/`) with minimal permissions, per-origin `optional_host_permissions` prompt recovery, dark obsidian + teal UI, and inline editable confirmation/comparison/consent cards.
- **Official Gmail OAuth 2.0 + Demo Mode Service** (`backend/services/gmail_service.py`, `backend/services/demo_data.py`) with privacy consent gating and atomic SQLite idempotency protection.
- **MILO Lens & Navigator** (`extension/background.js`, `backend/services/navigator_service.py`) combining Readability.js extraction, structured e-commerce DOM capture, Hinglish budget parsing, and `<UNTRUSTED_PAGE_CONTEXT>` prompt-injection defense.
- **Unified Streaming Tool Orchestrator** (`backend/services/orchestrator.py`) connecting chat, mail, lens, memory, and navigation in multi-step workflows.
