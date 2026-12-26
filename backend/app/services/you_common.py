import asyncio
import logging
from typing import Any, Dict, Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


class YouAPIError(Exception):
    """Base error for You.com API failures."""

    def __init__(self, message: str, status_code: Optional[int] = None, retryable: bool = False) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


class YouConfigurationError(YouAPIError):
    """Raised when YDC_API_KEY is missing or unconfigured."""


async def post_with_retries(
    url: str,
    payload: Dict[str, Any],
    timeout_seconds: float,
    max_retries: int = 2,
) -> Dict[str, Any]:
    """Send a POST request to a You.com API endpoint with retry and error handling."""
    settings = get_settings()
    if not settings.has_you_api_key:
        raise YouConfigurationError(
            "You.com API key (YDC_API_KEY) is not configured. Set YDC_API_KEY in backend/.env."
        )

    headers = {
        "X-API-Key": settings.ydc_api_key.strip(),
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    last_error: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_seconds)) as client:
                response = await client.post(url, headers=headers, json=payload)

            if response.status_code == 200:
                try:
                    data = response.json()
                    if not isinstance(data, dict):
                        raise YouAPIError("Unexpected non-object JSON response from You.com API.")
                    return data
                except ValueError as exc:
                    raise YouAPIError("Invalid JSON returned by You.com API.") from exc

            if response.status_code == 401 or response.status_code == 403:
                raise YouAPIError(
                    f"You.com API authentication failed (HTTP {response.status_code}). Check YDC_API_KEY.",
                    status_code=response.status_code,
                    retryable=False,
                )

            if response.status_code == 429:
                last_error = YouAPIError(
                    "You.com API rate limit exceeded (HTTP 429).",
                    status_code=429,
                    retryable=True,
                )
            elif 500 <= response.status_code < 600:
                last_error = YouAPIError(
                    f"You.com API server error (HTTP {response.status_code}).",
                    status_code=response.status_code,
                    retryable=True,
                )
            else:
                detail = response.text[:300] if response.text else "No details"
                raise YouAPIError(
                    f"You.com API returned HTTP {response.status_code}: {detail}",
                    status_code=response.status_code,
                    retryable=False,
                )

        except (httpx.TimeoutException, httpx.ConnectError, httpx.ReadError) as exc:
            last_error = YouAPIError(
                f"Network/timeout error calling You.com API: {exc.__class__.__name__}",
                retryable=True,
            )

        if attempt < max_retries:
            backoff = 1.5 * (2**attempt)
            logger.warning(
                "Retrying You.com API call (%s) in %.1fs (attempt %d/%d)",
                url,
                backoff,
                attempt + 1,
                max_retries,
            )
            await asyncio.sleep(backoff)

    assert last_error is not None
    raise last_error
