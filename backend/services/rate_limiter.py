"""Sliding-window rate limiter for auth brute-force protection and API abuse prevention."""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Deque


class SlidingWindowRateLimiter:
    """Thread-safe in-process sliding-window rate limiter keyed by (bucket, actor)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._windows: dict[str, Deque[float]] = {}

    def allow(self, key: str, max_requests: int, window_seconds: float) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._windows.setdefault(key, deque())
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - dq[0])) + 1)
                return False, retry_after
            dq.append(now)
            return True, 0


rate_limiter = SlidingWindowRateLimiter()
