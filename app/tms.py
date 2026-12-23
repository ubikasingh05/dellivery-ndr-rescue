"""TMS client: per-key rate limit, retries with backoff, pagination, idempotent writes."""
import hashlib
import json
import random
import threading
import time
from collections import deque

import httpx


class TMSError(RuntimeError):
    """The TMS could not be reached after all retries. A write may or may not have happened."""


class TMSRejected(RuntimeError):
    """The TMS refused the request (4xx), for example an unserviceable pincode."""

    def __init__(self, status, detail):
        super().__init__(f"HTTP {status}: {detail}")
        self.status, self.detail = status, detail


class RateLimiter:
    """At most `limit` calls in any `window` seconds."""

    def __init__(self, limit=30, window=60.0, clock=time.monotonic, sleep=time.sleep):
        self.limit, self.window = limit, window
        self.clock, self.sleep = clock, sleep
        self.calls = deque()
        self.lock = threading.Lock()

    def wait(self):
        with self.lock:
            while True:
                now = self.clock()
                while self.calls and now - self.calls[0] >= self.window:
                    self.calls.popleft()
                if len(self.calls) < self.limit:
                    self.calls.append(now)
                    return
                self.sleep(self.window - (now - self.calls[0]))


def idempotency_key(*parts) -> str:
    """Same intent gives the same key, even after a restart, so the TMS can dedupe."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


class TMSClient:
    """Create one per API key (see get_client), so the limiter sees every call."""

    def __init__(self, base_url, api_key, limiter=None, transport=None,
                 sleep=time.sleep, attempts=5):
        self.http = httpx.Client(base_url=base_url, timeout=10, transport=transport,
                                 headers={"Authorization": f"Bearer {api_key}"})
        self.limiter = limiter or RateLimiter()
        self.sleep, self.attempts = sleep, attempts

    def _request(self, method, path, **kwargs):
        for attempt in range(self.attempts):
            self.limiter.wait()
            delay = 2 ** attempt * 0.5 + random.random()
            try:
                response = self.http.request(method, path, **kwargs)
                if response.status_code == 429:
                    delay = float(response.headers.get("Retry-After", delay))
                elif response.status_code < 500:
                    if response.is_error:
                        raise TMSRejected(response.status_code, response.text[:200])
                    return response.json()
                error = f"HTTP {response.status_code}"
            except httpx.TransportError as exc:
                error = type(exc).__name__
            if attempt < self.attempts - 1:
                self.sleep(delay)
        raise TMSError(f"{method} {path} failed after {self.attempts} attempts: {error}")

    def _write(self, awb, action, body, key_parts):
        # Every retry sends the same Idempotency-Key, so a lost response cannot double-book.
        key = idempotency_key(*key_parts, action)
        return self._request("POST", f"/v1/shipments/{awb}/{action}", json=body,
                             headers={"Idempotency-Key": key})

    # Reads
    def list_ndr(self, status="open", page=1, per_page=50):
        return self._request("GET", "/v1/ndr",
                             params={"status": status, "page": page, "per_page": per_page})

    def iter_ndr(self, status="open"):
        page = 1
        while page:
            data = self.list_ndr(status, page)
            # Assumes the response holds one list of events. Confirm with scripts/probe.py.
            yield from next(v for v in data.values() if isinstance(v, list))
            page = data.get("next_page")

    def ndr_for(self, awb):
        return self._request("GET", "/v1/ndr", params={"awb": awb})

    def shipment(self, awb):
        return self._request("GET", f"/v1/shipments/{awb}")

    def pincode(self, pincode):
        return self._request("GET", f"/v1/pincodes/{pincode}")

    # Writes
    def reattempt(self, awb, ndr_id, date, slot, note=""):
        body = {"date": date, "slot": slot, "note": note}
        return self._write(awb, "reattempt", body, [awb, ndr_id, date, slot])

    def update_address(self, awb, ndr_id, address):
        return self._write(awb, "address", address, [awb, ndr_id, address])

    def prepaid(self, awb, ndr_id):
        return self._write(awb, "payment-mode", {"mode": "prepaid"}, [awb, ndr_id])

    def rto(self, awb, ndr_id, reason):
        return self._write(awb, "rto", {"reason": reason}, [awb, ndr_id])

    def opt_out(self, awb):
        return self._write(awb, "opt-out", {}, [awb])


_clients: dict[str, TMSClient] = {}
_clients_lock = threading.Lock()


def get_client(base_url, api_key) -> TMSClient:
    with _clients_lock:
        if api_key not in _clients:
            _clients[api_key] = TMSClient(base_url, api_key)
        return _clients[api_key]
