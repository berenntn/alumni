"""Thread-safe rolling-window and cooldown rate limiter for auth and email endpoints."""

import math
import threading
import time
from typing import Dict, List, Optional, Tuple, Union


class SlidingWindowRateLimiter:
    """Thread-safe rate limiter enforcing per-key cooldown and rolling-window caps."""

    def __init__(
        self,
        cooldown_seconds: int = 30,
        max_per_window: int = 5,
        window_seconds: int = 900,
    ) -> None:
        self._cooldown_seconds = cooldown_seconds
        self._max_per_window = max_per_window
        self._window_seconds = window_seconds
        self._history: Dict[str, List[float]] = {}
        self._lock = threading.Lock()

    @property
    def cooldown_seconds(self) -> int:
        return self._cooldown_seconds

    @property
    def max_per_window(self) -> int:
        return self._max_per_window

    @property
    def window_seconds(self) -> int:
        return self._window_seconds

    def check_and_record(
        self,
        key: Union[int, str],
        now: Optional[float] = None,
    ) -> Tuple[bool, int]:
        """Checks whether a request is allowed and records the attempt if permitted.

        Args:
            key: Identifier such as client IP or normalized email address.
            now: Optional monotonic/epoch timestamp override for deterministic tests.

        Returns:
            Tuple of (allowed: bool, retry_after_seconds: int).
        """
        current = time.monotonic() if now is None else float(now)
        bucket_key = str(key).strip().lower()

        with self._lock:
            timestamps = [
                ts
                for ts in self._history.get(bucket_key, [])
                if (current - ts) < self._window_seconds
            ]

            if timestamps and self._cooldown_seconds > 0:
                elapsed = current - timestamps[-1]
                if elapsed < self._cooldown_seconds:
                    retry_after = max(1, math.ceil(self._cooldown_seconds - elapsed))
                    self._history[bucket_key] = timestamps
                    return False, retry_after

            if len(timestamps) >= self._max_per_window:
                oldest = timestamps[0]
                retry_after = max(1, math.ceil(self._window_seconds - (current - oldest)))
                self._history[bucket_key] = timestamps
                return False, retry_after

            timestamps.append(current)
            self._history[bucket_key] = timestamps
            return True, 0

    def reset(self) -> None:
        """Clears all recorded rate-limit buckets (used for test isolation)."""
        with self._lock:
            self._history.clear()


__all__ = ["SlidingWindowRateLimiter"]
