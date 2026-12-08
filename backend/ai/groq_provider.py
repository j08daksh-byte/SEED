"""Groq provider implementation using OpenAI-compatible HTTP SSE streaming."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator, Optional

import httpx

from backend.ai.base import (
    AIProvider,
    AIProviderError,
    AIStreamEvent,
    ProviderCapabilities,
    ToolCall,
)
from backend.config import Settings

GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# Adapted from MILO FreeProviderAdapter allowlist & $0.00 spend guard
ALLOWED_FREE_MODELS: tuple[str, ...] = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
)
ENTERPRISE_ONLY_MODELS: tuple[str, ...] = ("llama-3.3-70b-versatile",)


class GroqProvider(AIProvider):
    """Groq adapter supporting streaming, structured tool calling, allowlist guard, and fallback models."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def capabilities(self) -> ProviderCapabilities:
        configured = self.settings.has_groq_key()
        has_vision = bool(self.settings.vision_model)
        note = (
            f"Connected via Groq ({self.settings.default_model})"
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

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.settings.groq_api_key}",
            "Content-Type": "application/json",
            "User-Agent": "MILO-Hackathon/1.0",
        }

    async def list_models(self) -> list[dict[str, Any]]:
        if not self.settings.has_groq_key():
            return []
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{GROQ_BASE_URL}/models", headers=self._headers())
            if resp.status_code != 200:
                raise AIProviderError(
                    code="provider_models_error",
                    message=f"Groq models check failed ({resp.status_code})",
                    status_code=resp.status_code,
                )
            data = resp.json()
            return [
                {
                    "id": m.get("id"),
                    "owned_by": m.get("owned_by"),
                    "context_window": m.get("context_window"),
                }
                for m in data.get("data", [])
            ]

    async def stream_chat(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: float = 0.35,
        max_tokens: int = 1800,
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
            requested = self.settings.default_model
        candidate_models = [requested]
        if (
            self.settings.fallback_model
            and self.settings.fallback_model in ALLOWED_FREE_MODELS
            and self.settings.fallback_model not in candidate_models
        ):
            candidate_models.append(self.settings.fallback_model)

        last_error: Optional[AIStreamEvent] = None
        for idx, active_model in enumerate(candidate_models):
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
                    # Only retry with fallback if nothing streamed yet and error is rate limit/model/transient
                    if not emitted_any and idx < len(candidate_models) - 1 and event.error_code in {
                        "rate_limited",
                        "model_unavailable",
                        "upstream_error",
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
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        tool_buffer: dict[int, dict[str, str]] = {}
        finish_reason = ""

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
                async with client.stream(
                    "POST",
                    f"{GROQ_BASE_URL}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                ) as resp:
                    if resp.status_code != 200:
                        body_text = (await resp.aread()).decode("utf-8", errors="ignore")
                        yield self._map_http_error(resp.status_code, body_text, model)
                        return

                    async for raw_line in resp.aiter_lines():
                        line = raw_line.strip()
                        if not line or not line.startswith("data:"):
                            continue
                        data_str = line[5:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue

                        choices = chunk.get("choices") or []
                        if not choices:
                            continue
                        choice = choices[0]
                        if choice.get("finish_reason"):
                            finish_reason = choice["finish_reason"]

                        delta = choice.get("delta") or {}
                        content_piece = delta.get("content")
                        if content_piece:
                            yield AIStreamEvent(kind="delta", text=content_piece, model_used=model)

                        for tc in delta.get("tool_calls") or []:
                            t_idx = int(tc.get("index", 0))
                            entry = tool_buffer.setdefault(
                                t_idx,
                                {"id": "", "name": "", "arguments": ""},
                            )
                            if tc.get("id"):
                                entry["id"] = tc["id"]
                            fn = tc.get("function") or {}
                            if fn.get("name"):
                                entry["name"] += fn["name"]
                            if fn.get("arguments"):
                                entry["arguments"] += fn["arguments"]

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
        except httpx.TimeoutException:
            yield AIStreamEvent(
                kind="error",
                error_code="network_timeout",
                error_message="AI provider request timed out. Please retry or check your connection.",
            )
        except httpx.RequestError as exc:
            yield AIStreamEvent(
                kind="error",
                error_code="network_unreachable",
                error_message=f"Could not reach Groq API ({exc.__class__.__name__}). Demo Mode remains available offline.",
            )

    @staticmethod
    def _map_http_error(status_code: int, body_text: str, model: str) -> AIStreamEvent:
        detail = body_text
        try:
            parsed = json.loads(body_text)
            detail = parsed.get("error", {}).get("message", body_text)
        except Exception:
            pass

        if status_code == 401:
            return AIStreamEvent(
                kind="error",
                error_code="invalid_api_key",
                error_message="Groq API key was rejected (401). Please update GROQ_API_KEY in Settings.",
            )
        if status_code == 429:
            return AIStreamEvent(
                kind="error",
                error_code="rate_limited",
                error_message=f"Groq rate limit reached for {model}: {detail}",
            )
        if status_code in (400, 404) and "model" in detail.lower():
            return AIStreamEvent(
                kind="error",
                error_code="model_unavailable",
                error_message=f"Model {model} unavailable: {detail}",
            )
        return AIStreamEvent(
            kind="error",
            error_code="upstream_error",
            error_message=f"Groq API error ({status_code}): {detail[:240]}",
        )
