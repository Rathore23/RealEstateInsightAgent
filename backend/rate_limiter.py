import time
import logging
from collections import defaultdict
from fastapi import Request, HTTPException
from config import RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW

logger = logging.getLogger(__name__)

# ip -> list of request timestamps
_request_log: dict[str, list[float]] = defaultdict(list)


async def rate_limit(request: Request) -> None:
    """Allow at most RATE_LIMIT_REQUESTS per RATE_LIMIT_WINDOW seconds per IP."""
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window_start = now - RATE_LIMIT_WINDOW

    # Purge timestamps outside the current window
    timestamps = [t for t in _request_log[ip] if t > window_start]
    if timestamps:
        _request_log[ip] = timestamps
    else:
        # Drop stale IPs entirely so the dict doesn't grow unbounded over time
        _request_log.pop(ip, None)

    if len(timestamps) >= RATE_LIMIT_REQUESTS:
        logger.warning("Rate limit exceeded for IP %s", ip)
        raise HTTPException(
            status_code=429,
            detail={"error": "Rate limit exceeded. Max 5 requests per minute."},
        )

    _request_log[ip].append(now)
