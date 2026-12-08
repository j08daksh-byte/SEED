"""Abstract base interfaces for provider-independent AI adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Callable, Optional


@dataclass
class ToolCall:
    id: str
    name: str
    arguments_json: str


@dataclass
class ProviderCapabilities:
    provider_name: str
    default_model: str
    fallback_model: Optional[str]
    supports_streaming: bool
    supports_tool_calling: bool
    supports_vision: bool
    vision_model: Optional[str] = None
    configured: bool = False
    status_note: str = ""


@dataclass
class AIStreamEvent:
    kind: str  # "delta" | "done" | "error"
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    model_used: str = ""
    finish_reason: str = ""
    usage_tokens: Optional[int] = None
    error_code: str = ""
    error_message: str = ""


class AIProviderError(Exception):
    """Structured error raised by AI providers."""

    def __init__(self, code: str, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class AIProvider(ABC):
    """Provider-independent interface for LLM completions and streaming."""

    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        raise NotImplementedError

    @abstractmethod
    async def list_models(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    async def stream_chat(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: float = 0.35,
        max_tokens: int = 1800,
        quota_reserve_fn: Optional[Callable[[str, str], tuple[bool, dict[str, int]]]] = None,
    ) -> AsyncIterator[AIStreamEvent]:
        raise NotImplementedError
