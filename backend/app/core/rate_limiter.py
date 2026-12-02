"""In-memory sliding-window rate limiter for guest scans, login brute-force protection, and email cooldowns."""

from collections import defaultdict, deque
import threading
import time


class SlidingWindowRateLimiter:
    """Thread-safe sliding window rate limiter keyed by scope + identifier."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def check_and_consume(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        """
        Check if an action is within its rate limit and record the event if allowed.

        Returns (allowed, retry_after_seconds).
        """
        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                oldest = bucket[0]
                retry_after = max(1, int(window_seconds - (now - oldest)) + 1)
                return False, retry_after

            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        """Clear all rate-limit counters (intended for isolated test runs)."""
        with self._lock:
            self._events.clear()


rate_limiter = SlidingWindowRateLimiter()
