"""Per-user in-memory rate limiting for endpoints that spend LLM tokens.

Sliding window per (scope, user). Single-process only; swap for a shared
store (Redis / a Supabase counter) if the backend ever runs multi-instance.
# ponytail: in-memory dict keyed by user, fine for one uvicorn worker
"""
import time
from collections import defaultdict, deque

from fastapi import HTTPException

_windows: dict[str, deque[float]] = defaultdict(deque)

DEFAULT_LIMIT = 5          # calls per window per user
DEFAULT_WINDOW = 60        # seconds


def rate_limit(scope: str, uid: str, limit: int = DEFAULT_LIMIT, window: int = DEFAULT_WINDOW) -> None:
    now = time.monotonic()
    q = _windows[f"{scope}:{uid}"]
    while q and q[0] <= now - window:
        q.popleft()
    if len(q) >= limit:
        retry = max(1, int(window - (now - q[0])))
        raise HTTPException(
            status_code=429,
            detail=f"Too many {scope} requests. Try again in about {retry}s.",
        )
    q.append(now)