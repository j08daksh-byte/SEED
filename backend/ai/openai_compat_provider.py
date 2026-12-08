"""OpenAI-compatible zero-spend provider adapter for OpenRouter (:free), Cerebras, and local Ollama."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator, Callable, Optional

import httpx

from backend.ai.base import (
    AIProvider,
    AIProviderError,
    AIStreamEvent,
    ProviderCapabilities,
    ToolCall,
)


class OpenAICompatibleProvider(AIProvider):
    """Generic streaming + tool-calling adapter for OpenRouter :free, Cerebras, or local Ollama."""

    def __init__(
        self,
        provider_name: str,
        base_url: str,
        default_model: str,
        api_key: str = "",
        require_free_suffix: bool = False,
        vision_model: str = "",
    ) -> None:
        self.provider_name = provider_name
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self.api_key = api_key.strip()
        self.require_free_suffix = require_free_suffix
        self.vision_model = vision_model.strip()

    def capabilities(self) -> ProviderCapabilities:
        is_local = self.provider_name == "ollama"
        configured = bool(self.api_key) or is_local
        return ProviderCapabilities(
            provider_name=self.provider_name,
            default_model=self.default_model,
            fallback_model=None,
            supports_streaming=True,
            supports_tool_calling=True,
            supports_vision=bool(self.vision_model),
            vision_model=self.vision_model or None,
            configured=configured,
            status_note=f"Connected via {self.provider_name} ({self.default_model})"
            if configured
            else f"{self.provider_name} not configured",
        )

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "User-Agent": "MILO-Hackathon/1.0"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def list_models(self) -> list[dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                r = await client.get(f"{self.base_url}/models", headers=self._headers())
                if r.status_code != 200:
                    return []
                data = r.json()
                return [{"id": m.get("id")} for m in (data.get("data") or []) if m.get("id")]
        except Exception as exc:
            raise AIProviderError("provider_models_error", str(exc)) from exc

    async def stream_chat(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: float = 0.35,
        max_tokens: int = 1800,
        quota_reserve_fn: Optional[Callable[[str, str], tuple[bool, dict[str, int]]]] = None,
    ) -> AsyncIterator[AIStreamEvent]:
        chosen_model = (model or self.default_model).strip()
        if self.require_free_suffix and not chosen_model.endswith(":free"):
            yield AIStreamEvent(
                kind="error",
                error_code="ineligible_model",
                error_message=f"Model '{chosen_model}' is not an explicit ':free' model for {self.provider_name}.",
            )
            return

        if quota_reserve_fn is not None:
            allowed, qinfo = quota_reserve_fn(self.provider_name, chosen_model)
            if not allowed:
                yield AIStreamEvent(
                    kind="error",
                    error_code="quota_budget_reached",
                    error_message=f"Quota budget reached ({qinfo.get('minute_requests')}/{qinfo.get('max_rpm')} RPM).",
                )
                return

        payload: dict[str, Any] = {
            "model": chosen_model,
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
            async with httpx.AsyncClient(timeout=httpx.Timeout(45.0, connect=8.0)) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                ) as resp:
                    if resp.status_code != 200:
                        txt = (await resp.aread()).decode("utf-8", errors="ignore")
                        yield AIStreamEvent(
                            kind="error",
                            error_code="upstream_error",
                            error_message=f"{self.provider_name} error ({resp.status_code}): {txt[:200]}",
                        )
                        return
                    async for raw_line in resp.aiter_lines():
                        line = raw_line.strip()
                        if not line.startswith("data:"):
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
                        if delta.get("content"):
                            yield AIStreamEvent(kind="delta", text=delta["content"], model_used=chosen_model)
                        for tc in delta.get("tool_calls") or []:
                            t_idx = int(tc.get("index", 0))
                            entry = tool_buffer.setdefault(t_idx, {"id": "", "name": "", "arguments": ""})
                            if tc.get("id"):
                                entry["id"] = tc["id"]
                            fn = tc.get("function") or {}
                            if fn.get("name"):
                                entry["name"] += fn["name"]
                            if fn.get("arguments"):
                                entry["arguments"] += fn["arguments"]

            tool_calls = [
                ToolCall(
                    id=e["id"] or f"call_{idx}",
                    name=e["name"],
                    arguments_json=e["arguments"] or "{}",
                )
                for idx, e in sorted(tool_buffer.items())
                if e["name"]
            ]
            yield AIStreamEvent(
                kind="done",
                tool_calls=tool_calls,
                model_used=chosen_model,
                finish_reason=finish_reason or ("tool_calls" if tool_calls else "stop"),
            )
        except httpx.RequestError as exc:
            yield AIStreamEvent(
                kind="error",
                error_code="network_unreachable",
                error_message=f"Could not reach {self.provider_name}: {exc}",
            )
