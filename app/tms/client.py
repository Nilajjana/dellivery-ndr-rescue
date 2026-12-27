import os
import threading
import time
from collections import deque
from urllib.parse import quote

import httpx

BASE_URL = os.getenv("TMS_BASE_URL", "https://d2fx6o52qv8n2b.cloudfront.net").rstrip(
    "/"
)
MAX_RETRY_AFTER = 60.0  # don't freeze a chat for longer than this


class TMSError(Exception):
    """Any failed TMS call. status_code is None if there was no HTTP error status."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class RateLimiter:
    """At most `limit` calls in any `window` seconds (per process)."""

    def __init__(self, limit: int = 28, window: float = 60.0):
        self.limit, self.window = limit, window
        self.calls: deque[float] = deque()
        self.lock = threading.Lock()

    def wait(self) -> None:
        while True:
            with self.lock:
                now = time.monotonic()
                while self.calls and now - self.calls[0] >= self.window:
                    self.calls.popleft()
                if len(self.calls) < self.limit:
                    self.calls.append(now)
                    return
                sleep_for = max(0.01, self.window - (now - self.calls[0]))
            time.sleep(sleep_for)


_limiters: dict[str, RateLimiter] = {}


def _retry_after(resp: httpx.Response, default: float) -> float:
    try:
        return max(0.0, float(resp.headers.get("Retry-After", default)))
    except ValueError:  # header can also be an HTTP date
        return default


class TMSClient:
    def __init__(self, api_key: str, base_url: str = BASE_URL, transport=None):
        self.limiter = _limiters.setdefault(api_key, RateLimiter())
        self.http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=15.0,
            transport=transport,
        )

    def close(self) -> None:
        self.http.close()

    def __enter__(self) -> "TMSClient":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        idem_key: str | None = None,
        attempts: int = 5,
        **kwargs,
    ) -> dict:
        headers = {"Idempotency-Key": idem_key} if idem_key else {}
        # Retrying a write without a key could perform it twice.
        if method != "GET" and not idem_key:
            attempts = 1

        last, status = "no attempt made", None
        for attempt in range(attempts):
            self.limiter.wait()
            delay = 2**attempt
            try:
                resp = self.http.request(method, path, headers=headers, **kwargs)
            except httpx.TransportError as exc:
                last, status = repr(exc), None
            else:
                status = resp.status_code
                if status == 429:
                    delay = _retry_after(resp, delay)
                elif status < 500:
                    if not resp.is_success:
                        raise TMSError(f"{status}: {resp.text[:300]}", status)
                    try:
                        return resp.json()
                    except ValueError as exc:
                        raise TMSError(
                            f"{method} {path}: response is not JSON"
                        ) from exc
                last = f"HTTP {status}"
                if delay > MAX_RETRY_AFTER:
                    break
            if attempt < attempts - 1:
                time.sleep(delay)
        raise TMSError(f"{method} {path} failed: {last}", status)

    def get_ndr(self, awb: str) -> dict:
        body = self._request("GET", "/v1/ndr", params={"awb": awb})
        data = body.get("data")
        if not data:
            raise TMSError(f"no NDR for {awb}")
        return data[0]

    def get_shipment(self, awb: str) -> dict:
        return self._request("GET", f"/v1/shipments/{quote(awb, safe='')}")

    def reattempt(
        self, awb: str, date: str, slot: str, note: str, idem_key: str
    ) -> dict:
        return self._request(
            "POST",
            f"/v1/shipments/{quote(awb, safe='')}/reattempt",
            json={"date": date, "slot": slot, "note": note},
            idem_key=idem_key,
        )
    def opt_out(self, awb: str, idem_key: str) -> dict:
        return self._request(
            "POST",
            f"/v1/shipments/{quote(awb, safe='')}/opt-out",
            idem_key=idem_key,
        )
    def update_address(
        self, awb: str, line1: str, landmark: str | None, pincode: str, idem_key: str) -> dict:
        return self._request(
            "POST",
            f"/v1/shipments/{quote(awb, safe='')}/address",
            json={"line1": line1, "landmark": landmark, "pincode": pincode},
            idem_key=idem_key,
        )

    def switch_to_prepaid(
        self, awb: str, idem_key: str
    ) -> dict:
        return self._request(
            "POST",
            f"/v1/shipments/{quote(awb, safe='')}/payment-mode",
            json={"payment_mode": "PREPAID"},
            idem_key=idem_key,
        )