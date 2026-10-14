import asyncio
from datetime import datetime
from typing import Optional
import httpx

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


async def request_with_retry(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    retries: int = 1,
    backoff_seconds: float = 1.0,
    **kwargs,
) -> httpx.Response:
    """Send a request, retrying a bounded number of times on transient failures."""
    last_exc: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            res = await client.request(method, url, **kwargs)
            if res.status_code not in RETRYABLE_STATUS or attempt == retries:
                return res
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            if attempt == retries:
                raise
        await asyncio.sleep(backoff_seconds * (attempt + 1))
    raise last_exc or RuntimeError("request_with_retry exhausted without a response")


def elapsed_ms(start) -> int:
    return int((datetime.utcnow() - start).total_seconds() * 1000)
