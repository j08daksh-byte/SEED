"""Groq provider implementation built on the official groq-python SDK (Apache-2.0)."""

from __future__ import annotations

import json
import re
from typing import Any, AsyncIterator, Callable, Optional

import groq
from groq import AsyncGroq

from backend.ai.base import (
    AIProvider,
    AIProviderError,
    AIStreamEvent,
    ProviderCapabilities,
    ToolCall,
)
from backend.config import Settings
from backend.services.context_compactor import ContextCompactor

# Adapted from MILO FreeProviderAdapter allowlist & $0.00 spend guard
ALLOWED_FREE_MODELS: tuple[str, ...] = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
)
ENTERPRISE_ONLY_MODELS: tuple[str, ...] = ("llama-3.3-70b-versatile",)

# Conservative per-model input token budgets leaving wide headroom for output + free TPM ceilings
MODEL_INPUT_TOKEN_BUDGET: dict[str, tuple[int, int]] = {
    "openai/gpt-oss-20b": (4500, 950),
    "qwen/qwen3.8-27b": (4200, 900),
    "openai/gpt-oss-120b": (5500, 1100),
}
_COMPACTOR = ContextCompactor()


def _sanitize_provider_error(raw: str) -> str:
    cleaned = re.sub(r"org_[a-zA-Z0-9]+", "[org]", str(raw or ""))
    cleaned = re.sub(r"https?://console\.groq\.com/\S+", "", cleaned)
    cleaned = re.sub(r"Error code:\s*\d+\s*-\s*\{.*\}", "", cleaned, flags=re.S).strip()
    return cleaned[:180] or "Temporary AI provider limit reached."


def _estimate_payload_tokens(messages: list[dict[str, Any]], tools: Optional[list[dict[str, Any]]]) -> int:
    total = _COMPACTOR.estimate_tokens(json.dumps(tools or [], ensure_ascii=False)) if tools else 0
    for m in messages:
        c = m.get("content")
        total += _COMPACTOR.estimate_tokens(c if isinstance(c, str) else json.dumps(c or "", ensure_ascii=False)) + 6
    return total


def _compact_messages_to_budget(
    messages: list[dict[str, Any]],
    tools: Optional[list[dict[str, Any]]],
    max_input_tokens: int,
) -> list[dict[str, Any]]:
    """Trim older history and compact oversized text blocks cleanly before inference."""
    out = [dict(m) for m in messages]
    if _estimate_payload_tokens(out, tools) <= max_input_tokens:
        return out

    # 1. Drop older middle history turns first (preserve system[0] and latest user/tool messages)
    while len(out) > 4 and _estimate_payload_tokens(out, tools) > max_input_tokens:
        # Remove index 1 (oldest non-system message) if not a tool reply tied to index 2
        out.pop(1)

    # 2. Compact non-system string contents progressively if still above budget
    for cap_chars in (3000, 1800, 1100):
        if _estimate_payload_tokens(out, tools) <= max_input_tokens:
            break
        for idx in range(1, len(out)):
            c = out[idx].get("content")
            if isinstance(c, str) and len(c) > cap_chars:
                out[idx]["content"] = _COMPACTOR.compact_prompt(c, max_chars=cap_chars)
    return out


class GroqProvider(AIProvider):
    """Groq adapter using official AsyncGroq SDK with allowlist guard and fallback models."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _client(self) -> AsyncGroq:
        # Disable implicit SDK retries to enforce strict bounded zero-spend control
        return AsyncGroq(
            api_key=self.settings.groq_api_key,
            timeout=45.0,
            max_retries=0,
        )

    def capabilities(self) -> ProviderCapabilities:
        configured = self.settings.has_groq_key()
        has_vision = bool(self.settings.vision_model)
        note = (
            f"Connected via official groq SDK ({self.settings.default_model})"
            if configured
            else "GROQ_API_KEY not configured"
        )
        return ProviderCapabilities(
            provider_name="groq",
            default_model=self.settings.default_model,
            fallback_model=self.settings.fallback_model,
            supports_streaming=True,
            supports_tool_calling=True,
            supports_vision=has_vision,
            vision_model=self.settings.vision_model or None,
            configured=configured,
            status_note=note,
        )

    async def list_models(self) -> list[dict[str, Any]]:
        if not self.settings.has_groq_key():
            return []
        try:
            async with self._client() as client:
                resp = await client.models.list()
                return [
                    {
                        "id": m.id,
                        "owned_by": getattr(m, "owned_by", None),
                        "context_window": getattr(m, "context_window", None),
                    }
                    for m in (resp.data or [])
                ]
        except groq.APIError as exc:
            raise AIProviderError(
                code="provider_models_error",
                message=f"Groq models check failed: {exc}",
                status_code=getattr(exc, "status_code", 502) or 502,
            ) from exc

    async def stream_chat(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: float = 0.35,
        max_tokens: int = 1800,
        quota_reserve_fn: Optional[Callable[[str, str], tuple[bool, dict[str, int]]]] = None,
    ) -> AsyncIterator[AIStreamEvent]:
        if not self.settings.has_groq_key():
            yield AIStreamEvent(
                kind="error",
                error_code="missing_api_key",
                error_message="Groq API key is not configured. Open Settings to add GROQ_API_KEY.",
            )
            return

        requested = (model or self.settings.default_model).strip()
        if requested in ENTERPRISE_ONLY_MODELS or requested not in ALLOWED_FREE_MODELS:
            yield AIStreamEvent(
                kind="error",
                error_code="ineligible_model",
                error_message=f"Model '{requested}' is not in Groq's verified free-tier allowlist {ALLOWED_FREE_MODELS}.",
            )
            return
        candidate_models = [requested]
        if (
            self.settings.fallback_model
            and self.settings.fallback_model in ALLOWED_FREE_MODELS
            and self.settings.fallback_model not in candidate_models
        ):
            candidate_models.append(self.settings.fallback_model)
        for free_mdl in ALLOWED_FREE_MODELS:
            if free_mdl not in candidate_models:
                candidate_models.append(free_mdl)

        last_error: Optional[AIStreamEvent] = None
        for idx, active_model in enumerate(candidate_models):
            in_budget, max_out = MODEL_INPUT_TOKEN_BUDGET.get(active_model, (4500, 950))
            bounded_max_tokens = min(int(max_tokens), max_out)
            prepared_msgs = _compact_messages_to_budget(messages, tools, in_budget)

            for shrink_pass in range(2):
                actual_est = _estimate_payload_tokens(prepared_msgs, tools) + bounded_max_tokens
                if quota_reserve_fn is not None:
                    try:
                        allowed, qinfo = quota_reserve_fn("groq", active_model, actual_est)
                    except TypeError:
                        allowed, qinfo = quota_reserve_fn("groq", active_model)
                    if not allowed:
                        yield AIStreamEvent(
                            kind="error",
                            error_code="quota_budget_reached",
                            error_message="Daily or per-minute AI quota limit reached. Using deterministic tools where available.",
                        )
                        return

                emitted_any = False
                retry_smaller = False
                async for event in self._stream_once(
                    messages=prepared_msgs,
                    tools=tools,
                    model=active_model,
                    temperature=temperature,
                    max_tokens=bounded_max_tokens,
                ):
                    if event.kind == "error":
                        last_error = event
                        if not emitted_any and event.error_code == "payload_too_large" and shrink_pass == 0:
                            # Shrink request aggressively rather than blindly resubmitting the oversized payload
                            prepared_msgs = _compact_messages_to_budget(prepared_msgs, tools, max(2000, in_budget // 2))
                            bounded_max_tokens = min(bounded_max_tokens, 600)
                            retry_smaller = True
                            break
                        if not emitted_any and idx < len(candidate_models) - 1 and event.error_code in {
                            "rate_limited",
                            "model_unavailable",
                            "upstream_error",
                            "network_timeout",
                        }:
                            break
                        yield event
                        return
                    emitted_any = True
                    yield event
                else:
                    return
                if not retry_smaller:
                    break

        if last_error:
            yield last_error

    async def _stream_once(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]],
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> AsyncIterator[AIStreamEvent]:
        tool_buffer: dict[int, dict[str, str]] = {}
        finish_reason = ""
        usage_tokens: Optional[int] = None

        bounded_tokens = max(64, min(int(max_tokens), 1800))
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": bounded_tokens,
            "stream": True,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        try:
            async with self._client() as client:
                stream = await client.chat.completions.create(**kwargs)
                async for chunk in stream:
                    u_obj = getattr(chunk, "usage", None) or getattr(getattr(chunk, "x_groq", None), "usage", None)
                    if u_obj is not None and getattr(u_obj, "total_tokens", None):
                        usage_tokens = int(u_obj.total_tokens)
                    choices = getattr(chunk, "choices", None) or []
                    if not choices:
                        continue
                    choice = choices[0]
                    if getattr(choice, "finish_reason", None):
                        finish_reason = choice.finish_reason

                    delta = getattr(choice, "delta", None)
                    if not delta:
                        continue
                    content_piece = getattr(delta, "content", None)
                    if content_piece:
                        yield AIStreamEvent(kind="delta", text=content_piece, model_used=model)

                    for tc in getattr(delta, "tool_calls", None) or []:
                        t_idx = int(getattr(tc, "index", 0) or 0)
                        entry = tool_buffer.setdefault(
                            t_idx,
                            {"id": "", "name": "", "arguments": ""},
                        )
                        if getattr(tc, "id", None):
                            entry["id"] = tc.id
                        fn = getattr(tc, "function", None)
                        if fn:
                            if getattr(fn, "name", None):
                                entry["name"] += fn.name
                            if getattr(fn, "arguments", None):
                                entry["arguments"] += fn.arguments

            tool_calls = [
                ToolCall(
                    id=entry["id"] or f"call_{idx}",
                    name=entry["name"],
                    arguments_json=entry["arguments"] or "{}",
                )
                for idx, entry in sorted(tool_buffer.items())
                if entry["name"]
            ]
            yield AIStreamEvent(
                kind="done",
                tool_calls=tool_calls,
                model_used=model,
                finish_reason=finish_reason or ("tool_calls" if tool_calls else "stop"),
                usage_tokens=usage_tokens,
            )
        except groq.AuthenticationError:
            yield AIStreamEvent(
                kind="error",
                error_code="invalid_api_key",
                error_message="Groq API key was rejected (401). Please update GROQ_API_KEY in Settings.",
            )
        except groq.RateLimitError as exc:
            raw = str(exc)
            lower = raw.lower()
            is_oversized = "request too large" in lower or ("requested" in lower and "limit" in lower and "please try again" not in lower)
            yield AIStreamEvent(
                kind="error",
                error_code="payload_too_large" if is_oversized else "rate_limited",
                error_message=(
                    "Request context was too large for free-tier limits; compacting and retrying."
                    if is_oversized
                    else f"Temporary free-tier rate limit on {model}; please retry in a few seconds."
                ),
            )
        except groq.APITimeoutError:
            yield AIStreamEvent(
                kind="error",
                error_code="network_timeout",
                error_message="AI provider timed out. Please retry.",
            )
        except groq.APIConnectionError:
            yield AIStreamEvent(
                kind="error",
                error_code="network_unreachable",
                error_message="AI provider temporarily unreachable. Local tools and Demo Mode remain available.",
            )
        except groq.APIStatusError as exc:
            msg = str(exc)
            lower = msg.lower()
            if exc.status_code == 413 or "request too large" in lower:
                code = "payload_too_large"
                clean_msg = "Request exceeded model token budget; retrying with compact context."
            elif exc.status_code in (400, 404) and "model" in lower:
                code = "model_unavailable"
                clean_msg = f"Model {model} unavailable; failing over."
            else:
                code = "upstream_error"
                clean_msg = f"AI provider error ({exc.status_code}): {_sanitize_provider_error(msg)}"
            yield AIStreamEvent(kind="error", error_code=code, error_message=clean_msg)
        except groq.APIError as exc:
            yield AIStreamEvent(
                kind="error",
                error_code="upstream_error",
                error_message=f"AI stream error: {_sanitize_provider_error(str(exc))}",
            )
