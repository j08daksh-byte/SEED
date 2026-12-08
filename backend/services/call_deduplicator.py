"""Thread-safe tool call deduplicator adapted from MILO CallDeduplicator."""

from __future__ import annotations

import copy
import hashlib
import json
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class _CacheEntry:
    result: dict[str, Any]
    expires_at: float


class ToolCallDeduplicator:
    """Short-TTL deterministic cache for read-only tool calls to save quota and latency."""

    def __init__(self, ttl_seconds: float = 60.0, max_entries: int = 128) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._lock = threading.RLock()
        self._cache: OrderedDict[str, _CacheEntry] = OrderedDict()

    @staticmethod
    def make_key(tool_name: str, args: dict[str, Any], scope: str = "") -> str:
        canonical = json.dumps({"tool": tool_name, "args": args, "scope": scope}, sort_keys=True)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[dict[str, Any]]:
        now = time.monotonic()
        with self._lock:
            entry = self._cache.get(key)
            if not entry:
                return None
            if now >= entry.expires_at:
                del self._cache[key]
                return None
            self._cache.move_to_end(key)
            return copy.deepcopy(entry.result)

    def put(self, key: str, result: dict[str, Any]) -> None:
        now = time.monotonic()
        with self._lock:
            self._cache[key] = _CacheEntry(result=copy.deepcopy(result), expires_at=now + self.ttl_seconds)
            self._cache.move_to_end(key)
            while len(self._cache) > self.max_entries:
                self._cache.popitem(last=False)
