"""In-memory rate limiting for presigned URL endpoints.

Per D-26: Rate limit presigned URL endpoints to 20 requests/minute per user.
Uses an in-memory sliding window approach to avoid external dependencies.

NOTE: This implementation uses process-local storage (module-level dict).
In multi-worker deployments (e.g. uvicorn --workers N), each worker process
enforces its own independent rate limit, effectively multiplying the allowed
requests by N. For production multi-worker deployments, replace with a
shared backend such as Redis.
"""

import threading
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status

from app.schemas.user import ErrorResponse


# Thread-safe rate limit storage: user_id -> list of request timestamps
_rate_limit_storage: dict[int, list[datetime]] = defaultdict(list)
_rate_limit_lock = threading.Lock()


def check_rate_limit(user_id: int, limit: int = 20, window: int = 60) -> bool:
    """Check if user is within rate limit using sliding window.

    Per D-26: 20 requests per 60 seconds per user.

    Args:
        user_id: ID of the user making the request.
        limit: Maximum number of requests allowed in the window.
        window: Time window in seconds.

    Returns:
        True if within limit, False if exceeded.
    """
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=window)

    with _rate_limit_lock:
        # Clean old entries outside the window
        _rate_limit_storage[user_id] = [
            ts for ts in _rate_limit_storage[user_id]
            if ts > cutoff
        ]

        # If empty after cleanup, record first request in new window
        if not _rate_limit_storage[user_id]:
            _rate_limit_storage[user_id].append(now)
            return True

        # Check limit
        if len(_rate_limit_storage[user_id]) >= limit:
            return False

        # Record current request
        _rate_limit_storage[user_id].append(now)
        return True


def enforce_rate_limit(user_id: int, limit: int = 20, window: int = 60) -> None:
    """Enforce rate limit, raising HTTPException if exceeded.

    Args:
        user_id: ID of the user making the request.
        limit: Maximum number of requests allowed in the window.
        window: Time window in seconds.

    Raises:
        HTTPException: 429 if rate limit exceeded.
    """
    if not check_rate_limit(user_id, limit=limit, window=window):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=ErrorResponse(
                detail="Rate limit exceeded. Try again in a minute.",
                code="RATE_LIMIT_EXCEEDED",
            ).model_dump(),
        )


def clear_rate_limits() -> None:
    """Clear all rate limit data. Used for testing."""
    with _rate_limit_lock:
        _rate_limit_storage.clear()
