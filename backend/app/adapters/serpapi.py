"""Shared boundary for SerpApi search listings; never expose provider credentials."""
import logging
import math
import os
import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlencode, urlparse

import httpx

from ..schemas import APIError, AgentResultEnvelope, AgentStatus, ErrorCode, Freshness, ProviderSource
from ..schemas.common import utc_now


class _RedactKey(logging.Filter):
    def filter(self, record):
        record.msg = re.sub(r"api_key=[^&\s\"]+", "api_key=REDACTED", record.getMessage())
        record.args = ()
        return True


logging.getLogger("httpx").addFilter(_RedactKey())


def amount(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Missing numeric price")
    if not math.isfinite(value) or value <= 0:
        raise ValueError("Invalid price")
    return float(value)


class SerpApiSearch:
    def __init__(self, transport=None):
        self.api_key = os.getenv("SERPAPI_API_KEY", "").strip()
        self.transport = transport

    def is_configured(self):
        return bool(self.api_key)

    def client(self):
        return httpx.AsyncClient(timeout=25, transport=self.transport)

    async def fetch(self, client, **parameters):
        if not self.is_configured():
            raise ValueError("SerpApi is not configured")
        # No automatic retries: quota/authentication failures must remain visible.
        response = await client.get("https://serpapi.com/search.json", params={
            **parameters, "api_key": self.api_key, "hl": "en",
        })
        if response.status_code != 200:
            raise ValueError(f"SerpApi returned HTTP {response.status_code}")
        payload = response.json()
        if not isinstance(payload, dict) or payload.get("error"):
            # Upstream errors may echo credentials or URLs. Keep them server-side.
            raise ValueError("SerpApi search failed or quota is exhausted")
        return payload

    def source(self, payload, engine, query, external_id):
        metadata = payload.get("search_metadata", {})
        retrieved = utc_now()
        freshness = Freshness.LIVE
        try:
            retrieved = datetime.strptime(metadata["created_at"], "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)
            if (utc_now() - retrieved).total_seconds() > 60:
                freshness = Freshness.CACHED
        except (KeyError, TypeError, ValueError):
            pass
        path = "flights" if engine == "flights" else "hotels"
        url = metadata.get(f"google_{path}_url", "")
        parsed = urlparse(url)
        if (parsed.scheme != "https" or parsed.netloc != "www.google.com"
                or not parsed.path.startswith(f"/travel/{path}") or "api_key" in parse_qs(parsed.query)):
            url = f"https://www.google.com/travel/{path}?{urlencode({'q': query})}"
        return ProviderSource(provider=f"SerpApi / Google {path.title()}", external_id=external_id,
                              url=url,
                              retrieved_at=retrieved, freshness=freshness)

    def failure(self, agent_name, message):
        return AgentResultEnvelope(agent_name=agent_name, status=AgentStatus.FAILED, data=[],
                                   error=APIError(code=ErrorCode.PROVIDER_ERROR, message=message),
                                   warnings=["Live search failed. No demo prices were substituted."])
