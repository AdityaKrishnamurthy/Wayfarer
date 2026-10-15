import os
from ipaddress import ip_address
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

from ..schemas import ErrorCode


class PerIpRateLimit:
    def __init__(self, limit: int = 10, window_seconds: int = 3600, max_clients: int = 10000):
        self.limit = limit
        self.window_seconds = window_seconds
        self.max_clients = max_clients
        self._lock = Lock()
        self._window_end = 0.0
        self._counts: dict[str, int] = {}

    async def __call__(self, request: Request) -> None:
        if os.getenv("APP_ENV") != "production":
            return

        peer = request.client.host if request.client else "unknown"
        if os.getenv("TRUST_RENDER_PROXY") == "1":
            # Render's public ingress overwrites this header. Leave disabled on direct deployments.
            header = request.headers.get("cf-connecting-ip", "")
            try:
                peer = str(ip_address(header))
            except ValueError:
                pass

        with self._lock:
            now = monotonic()
            if now >= self._window_end:
                self._counts.clear()
                self._window_end = now + self.window_seconds

            count = self._counts.get(peer, 0)
            if count >= self.limit or (peer not in self._counts and len(self._counts) >= self.max_clients):
                raise HTTPException(
                    status_code=429,
                    detail={"code": ErrorCode.RATE_LIMITED.value, "message": "Too many requests. Try again later."},
                    headers={"Retry-After": str(ceil(self._window_end - now))},
                )
            self._counts[peer] = count + 1


limit_research = PerIpRateLimit()
limit_preference_parsing = PerIpRateLimit()
