import asyncio

import pytest
from fastapi import HTTPException, Request

from auth import verify_api_key
from config import API_KEY


def make_request(headers: dict) -> Request:
    scope = {
        "type": "http",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": ("127.0.0.1", 12345),
    }
    return Request(scope)


def test_missing_api_key_rejected():
    request = make_request({})
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(verify_api_key(request))
    assert exc_info.value.status_code == 401


def test_wrong_api_key_rejected():
    request = make_request({"X-API-Key": "definitely-wrong-key"})
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(verify_api_key(request))
    assert exc_info.value.status_code == 401


def test_correct_api_key_accepted():
    request = make_request({"X-API-Key": API_KEY})
    asyncio.run(verify_api_key(request))  # must not raise
