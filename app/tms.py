"""TMS client: rate limit, retry with backoff, pagination, idempotent writes."""
import collections, hashlib, json, random, threading, time
import httpx
from . import config
from .pii import get_logger

log = get_logger()

class TMSError(Exception):
    def __init__(self, msg, status=None, body=None):
        super().__init__(msg)
        self.status, self.body = status, body

class RateLimiter:
    """Sliding window: at most `limit` calls in any `window` seconds."""
    def __init__(self, limit=28, window=60.0, clock=time.monotonic, sleep=time.sleep):
        self.limit, self.window, self.clock, self.sleep = limit, window, clock, sleep
        self.calls, self.lock = collections.deque(), threading.Lock()

    def acquire(self):
        while True:
            with self.lock:
                now = self.clock()
                while self.calls and now - self.calls[0] >= self.window:
                    self.calls.popleft()
                if len(self.calls) < self.limit:
                    self.calls.append(now)
                    return
                wait = self.window - (now - self.calls[0])
            self.sleep(max(wait, 0.01))

def records(body):
    """Accept a list, a wrapper object or a single record."""
    if isinstance(body, list):
        return body
    for k in ("items", "data", "events", "ndr", "results"):
        if isinstance(body.get(k), list):
            return body[k]
        if isinstance(body.get(k), dict):
            return [body[k]]
    return [body] if body.get("awb") else []

def idempotency_key(ndr_id, action, payload):
    raw = json.dumps([ndr_id, action, payload], sort_keys=True, ensure_ascii=False)
    return "ndr-" + hashlib.sha256(raw.encode()).hexdigest()[:40]

_limiters, _guard = {}, threading.Lock()

class TMSClient:
    def __init__(self, api_key, base_url=None, http=None, max_attempts=6, sleep=time.sleep):
        self.api_key, self.max_attempts, self.sleep = api_key, max_attempts, sleep
        self.http = http or httpx.Client(base_url=base_url or config.TMS_BASE_URL, timeout=12)
        with _guard:
            self.limiter = _limiters.setdefault(api_key, RateLimiter())

    def request(self, method, path, *, json_body=None, params=None, idem=None):
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if idem:
            headers["Idempotency-Key"] = idem   # same key on every retry
        last = None
        for attempt in range(self.max_attempts):
            self.limiter.acquire()
            delay = min(0.4 * 2 ** attempt, 4) + random.random() * 0.2
            try:
                r = self.http.request(method, path, json=json_body, params=params, headers=headers)
            except httpx.HTTPError as e:        # includes a lost response
                last = TMSError(f"network: {type(e).__name__}")
            else:
                if r.status_code < 300:
                    return r.json() if r.content else {}
                last = TMSError(f"HTTP {r.status_code}", r.status_code, r.text[:300])
                if r.status_code == 429:
                    delay = float(r.headers.get("Retry-After", 2) or 2)
                elif r.status_code < 500:
                    raise last
            log.warning("TMS %s %s attempt %d failed: %s", method, path.split("?")[0], attempt + 1, last)
            if attempt + 1 < self.max_attempts:
                self.sleep(delay)
        raise last

    def iter_ndr(self, status="open", per_page=50, max_pages=100):
        page = 1
        for _ in range(max_pages):
            body = self.request("GET", "/v1/ndr", params={"status": status, "page": page, "per_page": per_page})
            yield from records(body)
            page = body.get("next_page") if isinstance(body, dict) else None
            if not page:
                return

    def ndr_for(self, awb):
        for rec in records(self.request("GET", "/v1/ndr", params={"awb": awb})):
            if rec.get("awb") == awb:
                return rec
        raise TMSError("no NDR for this shipment", 404)

    def shipment(self, awb):
        return self.request("GET", f"/v1/shipments/{awb}")

    def pincode_ok(self, pin):
        try:
            body = self.request("GET", f"/v1/pincodes/{pin}")
        except TMSError as e:
            if e.status in (400, 404, 422):
                return False
            raise
        return bool(body.get("serviceable", body.get("is_serviceable", True)))

    def write(self, awb, ndr_id, action, payload):
        """action: reattempt | address | payment-mode | rto | opt-out. Safe to call again."""
        return self.request("POST", f"/v1/shipments/{awb}/{action}", json_body=payload,
                            idem=idempotency_key(ndr_id, action, payload))
