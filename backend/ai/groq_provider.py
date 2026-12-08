"""Groq provider implementation built on the official groq-python SDK (Apache-2.0)."""

from __future__ import annotations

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

# Adapted from MILO FreeProviderAdapter allowlist & $0.00 spend guard
ALLOWED_FREE_MODELS: tuple[str, ...] = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
)
ENTERPRISE_ONLY_MODELS: tuple[str, ...] = ("llama-3.3-70b-versatile",)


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
            if quota_reserve_fn is not None:
                allowed, qinfo = quota_reserve_fn("groq", active_model)
                if not allowed:
                    yield AIStreamEvent(
                        kind="error",
                        error_code="quota_budget_reached",
                        error_message=(
                            f"Zero-spend safety ceiling reached before request (global {qinfo.get('minute_requests')}/{qinfo.get('max_rpm')} RPM, "
                            f"{qinfo.get('day_requests')}/{qinfo.get('max_rpd')} RPD, {qinfo.get('day_tokens')}/{qinfo.get('max_tpd')} TPD | "
                            f"user {qinfo.get('user_minute_requests')}/{qinfo.get('user_max_rpm')} RPM, "
                            f"{qinfo.get('user_day_tokens')}/{qinfo.get('user_max_tpd')} TPD)."
                        ),
                    )
                    return

            emitted_any = False
            async for event in self._stream_once(
                messages=messages,
                tools=tools,
                model=active_model,
                temperature=temperature,
                max_tokens=max_tokens,
            ):
                if event.kind == "error":
                    last_error = event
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
            )
        except groq.AuthenticationError:
            yield AIStreamEvent(
                kind="error",
                error_code="invalid_api_key",
                error_message="Groq API key was rejected (401). Please update GROQ_API_KEY in Settings.",
            )
        except groq.RateLimitError as exc:
            yield AIStreamEvent(
                kind="error",
                error_code="rate_limited",
                error_message=f"Groq rate limit reached for {model}: {exc}",
            )
        except groq.APITimeoutError:
            yield AIStreamEvent(
                kind="error",
                error_code="network_timeout",
                error_message="AI provider request timed out. Please retry or check your connection.",
            )
        except groq.APIConnectionError as exc:
            yield AIStreamEvent(
                kind="error",
                error_code="network_unreachable",
                error_message=f"Could not reach Groq API ({exc.__class__.__name__}). Demo Mode remains available offline.",
            )
        except groq.APIStatusError as exc:
            msg = str(exc)
            code = "model_unavailable" if (exc.status_code in (400, 404) and "model" in msg.lower()) else "upstream_error"
            yield AIStreamEvent(
                kind="error",
                error_code=code,
                error_message=f"Groq API error ({exc.status_code}): {msg[:240]}",
            )
        except groq.APIError as exc:
            yield AIStreamEvent(
                kind="error",
                error_code="upstream_error",
                error_message=f"Groq stream error ({exc.__class__.__name__}): {str(exc)[:240]}",
            )
