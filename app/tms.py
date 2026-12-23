"""TMS HTTP client: rate limit and retries. Endpoint methods come after reading the docs."""
import random
import time
from collections import deque

import httpx


class RateLimiter:
    """At most `limit` calls in any `window` seconds."""

    def __init__(self, limit=30, window=60.0, clock=time.monotonic, sleep=time.sleep):
        self.limit, self.window = limit, window
        self.clock, self.sleep = clock, sleep
        self.calls = deque()

    def wait(self):
        while True:
            now = self.clock()
            while self.calls and now - self.calls[0] >= self.window:
                self.calls.popleft()
            if len(self.calls) < self.limit:
                self.calls.append(now)
                return
            self.sleep(self.window - (now - self.calls[0]))


class TMSClient:
    """Create one per API key and reuse it, so the limiter sees every call."""

    def __init__(self, base_url, api_headers, limiter=None, transport=None, sleep=time.sleep):
        # api_headers: the auth header, in whatever form the TMS docs ask for.
        self.http = httpx.Client(base_url=base_url, headers=api_headers,
                                 timeout=10, transport=transport)
        self.limiter = limiter or RateLimiter()
        self.sleep = sleep

    def get(self, path, params=None, attempts=5):
        """Retry reads only. A write may succeed even if its response is lost,
        so writes must check the shipment's state before being sent again."""
        for attempt in range(attempts):
            self.limiter.wait()
            try:
                response = self.http.get(path, params=params)
                if response.status_code != 429 and response.status_code < 500:
                    response.raise_for_status()
                    return response.json()
                error = f"HTTP {response.status_code}"
            except httpx.TransportError as exc:
                error = type(exc).__name__
            if attempt < attempts - 1:
                self.sleep(2 ** attempt + random.random())
        raise RuntimeError(f"TMS GET {path} failed after {attempts} attempts: {error}")
