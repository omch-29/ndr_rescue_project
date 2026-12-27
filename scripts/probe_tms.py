"""Check the client against the REAL sandbox.  python -m scripts.probe_tms
Creates its own test tenant, prints response shapes and checks idempotency. Prints no API key."""
import datetime as dt, json, sys
import httpx
from app import config, nlu
from app.tms import TMSClient, TMSError, records

def show(label, body):
    print(f"\n== {label}\n{json.dumps(body, ensure_ascii=False)[:900]}")

def main():
    import os, time
    key = os.environ.get("PROBE_KEY")
    if key:
        return run(key)
    for attempt in range(8):                      # the sandbox is flaky: retry 5xx
        try:
            r = httpx.post(f"{config.TMS_BASE_URL}/v1/sandbox/tenants", json={"name": "probe"}, timeout=30)
        except httpx.HTTPError as e:
            print("network error:", type(e).__name__); r = None
        if r is not None and r.status_code < 300:
            break
        if r is not None:
            print(f"attempt {attempt + 1}: HTTP {r.status_code} {r.text[:200]}")
            if r.status_code < 500 and r.status_code != 429:
                sys.exit("Request was rejected (not a flaky error). Send me the line above.")
        time.sleep(min(2 ** attempt, 15))
    else:
        sys.exit("Sandbox kept failing. Wait a few minutes and run again.")
    body = r.json()
    print("tenant response fields:", list(body))
    key = body.get("api_key") or body.get("key") or body.get("token")
    if not key:
        sys.exit(f"Could not find the key. Response fields: {list(body)}")
    run(key)

def run(key):
    c = TMSClient(key)
    made = c.request("POST", "/v1/sandbox/ndr", json_body={"reason_code": "CUSTOMER_NOT_REACHABLE",
                                                          "language": "en", "customer_name": "Test User"})
    show("create sandbox NDR", made)
    awb = made.get("awb") or records(made)[0]["awb"]
    show("list page 1", c.request("GET", "/v1/ndr", params={"status": "open", "page": 1, "per_page": 2}))
    show("by awb", c.request("GET", "/v1/ndr", params={"awb": awb}))
    print("\nparsed NDR ok:", c.ndr_for(awb)["awb"] == awb)
    show("pincode 560038", c.request("GET", "/v1/pincodes/560038"))
    try:
        show("pincode 999999", c.request("GET", "/v1/pincodes/999999"))
    except TMSError as e:
        show("pincode 999999 error", {"status": e.status, "body": e.body})
    day = nlu.today() + dt.timedelta(1)
    day += dt.timedelta(day.weekday() == 6)
    payload = {"date": day.isoformat(), "slot": "morning", "note": "probe"}
    for n in (1, 2):
        show(f"reattempt write {n} (same idempotency key)", c.write(awb, "probe", "reattempt", payload))
    show("shipment (should show ONE reattempt)", c.shipment(awb))

if __name__ == "__main__":
    main()
