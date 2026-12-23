import os
import threading
import time
from collections import deque

import httpx

BASE_URL = os.getenv("TMS_BASE_URL", "https://d2fx6o52qv8n2b.cloudfront.net").rstrip("/")


class TMSError(Exception):
    pass


class RateLimiter:
    """At most `limit` calls in any `window` seconds."""

    def __init__(self, limit: int = 28, window: float = 60.0):
        self.limit, self.window = limit, window
        self.calls: deque[float] = deque()
        self.lock = threading.Lock()

    def wait(self) -> None:
        with self.lock:
            while True:
                now = time.monotonic()
                while self.calls and now - self.calls[0] >= self.window:
                    self.calls.popleft()
                if len(self.calls) < self.limit:
                    self.calls.append(now)
                    return
                time.sleep(self.window - (now - self.calls[0]))


_limiters: dict[str, RateLimiter] = {}  # the TMS limits per key


class TMSClient:
    def __init__(self, api_key: str, base_url: str = BASE_URL, transport=None):
        self.limiter = _limiters.setdefault(api_key, RateLimiter())
        self.http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=15.0,
            transport=transport,
        )

    def _request(self, method: str, path: str, *, idem_key: str | None = None,
                 attempts: int = 5, **kwargs) -> dict:
        headers = {"Idempotency-Key": idem_key} if idem_key else {}
        last = "no attempt made"
        for attempt in range(attempts):
            self.limiter.wait()
            delay = 2 ** attempt
            try:
                resp = self.http.request(method, path, headers=headers, **kwargs)
            except httpx.TransportError as exc:
                last = repr(exc)
            else:
                if resp.status_code == 429:
                    delay = float(resp.headers.get("Retry-After", delay))
                elif resp.status_code < 500:
                    if resp.is_error:  # bad request: retrying will not help
                        raise TMSError(f"{resp.status_code}: {resp.text}")
                    return resp.json()
                last = f"HTTP {resp.status_code}"
            if attempt < attempts - 1:
                time.sleep(delay)
        raise TMSError(f"{method} {path} failed: {last}")

    # reads
    def list_ndrs(self, status: str = "open"):
        page = 1
        while page:
            body = self._request("GET", "/v1/ndr",
                                 params={"status": status, "page": page, "per_page": 50})
            yield from body["data"]
            page = body.get("next_page")

    def get_ndr(self, awb: str) -> dict:
        data = self._request("GET", "/v1/ndr", params={"awb": awb})["data"]
        if not data:
            raise TMSError(f"no NDR for {awb}")
        return data[0]
    
    def get_shipment(self, awb: str) -> dict:
        return self._request("GET", f"/v1/shipments/{awb}")

    def check_pincode(self, pincode: str) -> dict:
        return self._request("GET", f"/v1/pincodes/{pincode}")

    # writes: idem_key must stay the same for every retry of one decision
    def _write(self, awb: str, action: str, body: dict, idem_key: str) -> dict:
        return self._request("POST", f"/v1/shipments/{awb}/{action}",
                             json=body, idem_key=idem_key)

    def reattempt(self, awb, date, slot, note, idem_key):
        return self._write(awb, "reattempt", {"date": date, "slot": slot, "note": note}, idem_key)

    def update_address(self, awb, address: dict, idem_key):
        return self._write(awb, "address", address, idem_key)

    def set_prepaid(self, awb, idem_key):
        return self._write(awb, "payment-mode", {"mode": "prepaid"}, idem_key)

    def mark_rto(self, awb, reason, idem_key):
        return self._write(awb, "rto", {"reason": reason}, idem_key)

    def opt_out(self, awb, idem_key):
        return self._write(awb, "opt-out", {}, idem_key)