import asyncio
import time
from collections import defaultdict

import pytest
from fastapi import HTTPException, Request

import rate_limiter


def make_request(ip: str) -> Request:
    scope = {"type": "http", "headers": [], "client": (ip, 12345)}
    return Request(scope)


def test_allows_requests_up_to_configured_max(monkeypatch):
    monkeypatch.setattr(rate_limiter, "_request_log", defaultdict(list))
    monkeypatch.setattr(rate_limiter, "RATE_LIMIT_REQUESTS", 3)
    monkeypatch.setattr(rate_limiter, "RATE_LIMIT_WINDOW", 60)

    request = make_request("9.9.9.9")
    for _ in range(3):
        asyncio.run(rate_limiter.rate_limit(request))  # must not raise

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(rate_limiter.rate_limit(request))
    assert exc_info.value.status_code == 429


def test_different_ips_have_independent_limits(monkeypatch):
    monkeypatch.setattr(rate_limiter, "_request_log", defaultdict(list))
    monkeypatch.setattr(rate_limiter, "RATE_LIMIT_REQUESTS", 1)
    monkeypatch.setattr(rate_limiter, "RATE_LIMIT_WINDOW", 60)

    asyncio.run(rate_limiter.rate_limit(make_request("1.1.1.1")))  # must not raise
    asyncio.run(rate_limiter.rate_limit(make_request("2.2.2.2")))  # must not raise (different IP)

    with pytest.raises(HTTPException):
        asyncio.run(rate_limiter.rate_limit(make_request("1.1.1.1")))


def test_stale_entries_are_purged_not_left_growing_forever(monkeypatch):
    monkeypatch.setattr(rate_limiter, "_request_log", defaultdict(list))
    monkeypatch.setattr(rate_limiter, "RATE_LIMIT_REQUESTS", 5)
    monkeypatch.setattr(rate_limiter, "RATE_LIMIT_WINDOW", 60)

    stale_ip = "8.8.8.8"
    rate_limiter._request_log[stale_ip] = [time.monotonic() - 3600]  # 1 hour old

    asyncio.run(rate_limiter.rate_limit(make_request(stale_ip)))

    # The stale timestamp should have been purged, leaving only the fresh one just recorded
    assert len(rate_limiter._request_log[stale_ip]) == 1
