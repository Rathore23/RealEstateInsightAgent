import logging
from fastapi import Request, HTTPException
from config import API_KEY

logger = logging.getLogger(__name__)


async def verify_api_key(request: Request) -> None:
    """Validate the X-API-Key header against the configured API key."""
    provided_key = request.headers.get("X-API-Key", "")
    if not API_KEY or provided_key != API_KEY:
        logger.warning(
            "Unauthorized request from %s — invalid or missing API key",
            request.client.host if request.client else "unknown",
        )
        raise HTTPException(
            status_code=401,
            detail={"error": "Invalid or missing API key"},
        )
