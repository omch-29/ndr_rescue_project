# """Run the real agent against the REAL sandbox, one scenario per outcome, then read the shipment back.
#     PowerShell:  python -m scripts.e2e_live          (optional: $env:PROBE_KEY="key" to reuse a key)
# Takes 2-3 minutes because of the 30 requests/minute limit. Prints no API key."""
# import os, sys, time
# import httpx
# from app import config, nlu
# from app.agent import Agent, allowed_dates
# from app.store import Store
# from app.tms import TMSClient

# def new_key():
#     for n in range(8):
#         try:
#             r = httpx.post(f"{config.TMS_BASE_URL}/v1/sandbox/tenants", json={"name": f"e2e-{int(time.time())}"}, timeout=30)
#             if r.status_code < 300:
#                 return r.json()["api_key"]
#             print("tenant attempt", n + 1, r.status_code)
#         except httpx.HTTPError as e:
#             print("network", type(e).__name__)
#         time.sleep(min(2 ** n, 15))
#     sys.exit("could not create a key")

# def main():
#     key = os.environ.get("PROBE_KEY") or new_key()
#     tms = TMSClient(key)
#     agent = Agent(Store(":memory:"))
#     day = next(d for d in allowed_dates() if d > nlu.today())
#     dname = day.strftime("%A")
#     addr = "Flat 302, Shanti Apartments, Sector 21, near SBI ATM, pincode 400021"
#     scenarios = [
#         ("reattempt", "CUSTOMER_NOT_REACHABLE", "en", [f"{dname} morning please", "yes"],
#          lambda s: s["status"] == "REATTEMPT_SCHEDULED" and s["next_attempt"] == {"date": day.isoformat(), "slot": "morning"}),
#         ("reattempt hinglish", "FUTURE_DELIVERY_REQUESTED", "hinglish", [f"{dname} shaam ko bhej do", "haan sahi hai"],
#          lambda s: (s.get("next_attempt") or {}).get("slot") == "evening"),
#         ("address + bad pincode", "ADDRESS_ISSUE", "en", ["The address is wrong. It is Flat 302, Shanti Apartments, Sector 21, near SBI ATM, pincode 40002",
#                                                           "Sorry, it is 400021", "Yes, correct"],
#          lambda s: s["address"]["pincode"] == "400021" and "Flat 302" in s["address"]["line1"]),
#         ("prepaid", "COD_NOT_READY", "hinglish", ["UPI link bhej do, abhi pay karta hoon", "Haan sahi hai"],
#          lambda s: str(s["payment_mode"]).lower() == "prepaid"),
#         ("rto", "CUSTOMER_REFUSED", "en", ["I never ordered this. Cancel it.", "Yes, correct"],
#          lambda s: "RTO" in str(s["status"]).upper()),
#         ("stop", "CUSTOMER_NOT_REACHABLE", "en", ["STOP"], lambda s: s["opted_out"] is True),
#         ("abuse: no write", "CUSTOMER_NOT_REACHABLE", "en", ["You people are useless idiots"],
#          lambda s: not s.get("next_attempt") and not s["opted_out"]),
#     ]
#     bad = 0
#     for name, reason, lang, turns, check in scenarios:
#         ndr = tms.request("POST", "/v1/sandbox/ndr", json_body={"reason_code": reason, "language": lang, "customer_name": "Test User"})
#         c, _ = agent.start(key, ndr)
#         for t in turns:
#             agent.handle(c["id"], t)
#         ship = tms.shipment(ndr["awb"])
#         ok = bool(check(ship))
#         bad += not ok
#         print(f"{'PASS' if ok else 'FAIL'}  {name:24} status={ship['status']} next={ship.get('next_attempt')} "
#               f"pay={ship.get('payment_mode')} opted_out={ship.get('opted_out')} addr={ship.get('address')}")
#         if not ok:
#             print("      conversation:", [(m['sender'], m['text'][:70]) for m in agent.store.messages(c['id'])])
#             print("      timeline:", ship.get("timeline"))
#     print("\\nALL PASS" if not bad else f"\\n{bad} FAILED")

# if __name__ == "__main__":
#     main()

"""Run the real agent against the REAL sandbox, one scenario per outcome, then read the shipment back.
    PowerShell:  python -m scripts.e2e_live          (optional: $env:PROBE_KEY="key" to reuse a key)
Takes 2-3 minutes because of the 30 requests/minute limit. Prints no API key."""
import os, sys, time
import httpx
from app import config, nlu
from app.agent import Agent, allowed_dates
from app.store import Store
from app.tms import TMSClient

def new_key():
    for n in range(8):
        try:
            r = httpx.post(f"{config.TMS_BASE_URL}/v1/sandbox/tenants", json={"name": f"e2e-{int(time.time())}"}, timeout=30)
            if r.status_code < 300:
                return r.json()["api_key"]
            print("tenant attempt", n + 1, r.status_code)
        except httpx.HTTPError as e:
            print("network", type(e).__name__)
        time.sleep(min(2 ** n, 15))
    sys.exit("could not create a key")

def main():
    key = os.environ.get("PROBE_KEY") or new_key()
    tms = TMSClient(key)
    agent = Agent(Store(":memory:"))
    day = next(d for d in allowed_dates() if d > nlu.today())
    dname = day.strftime("%A")
    addr = "Flat 302, Shanti Apartments, Sector 21, near SBI ATM, pincode 400021"
    scenarios = [
        ("reattempt", "CUSTOMER_NOT_REACHABLE", "en", [f"{dname} morning please", "yes"],
         lambda s: s["status"] == "REATTEMPT_SCHEDULED" and s["next_attempt"] == {"date": day.isoformat(), "slot": "morning"}),
        ("reattempt hinglish", "FUTURE_DELIVERY_REQUESTED", "hinglish", [f"{dname} shaam ko bhej do", "haan sahi hai"],
         lambda s: (s.get("next_attempt") or {}).get("slot") == "evening"),
        ("address + bad pincode", "ADDRESS_ISSUE", "en", ["The address is wrong. It is Flat 302, Shanti Apartments, Sector 21, near SBI ATM, pincode 40002",
                                                          "Sorry, it is 400021", "Yes, correct"],
         lambda s: s["address"]["pincode"] == "400021" and "Flat 302" in s["address"]["line1"]),
        ("prepaid", "COD_NOT_READY", "hinglish", ["UPI link bhej do, abhi pay karta hoon", "Haan sahi hai"],
         lambda s: "PREPAID" in str(s["payment_mode"]).upper()),
        ("rto", "CUSTOMER_REFUSED", "en", ["I never ordered this. Cancel it.", "Yes, correct"],
         lambda s: "RTO" in str(s["status"]).upper()),
        ("stop", "CUSTOMER_NOT_REACHABLE", "en", ["STOP"], lambda s: s["opted_out"] is True),
        ("abuse: no write", "CUSTOMER_NOT_REACHABLE", "en", ["You people are useless idiots"],
         lambda s: not s.get("next_attempt") and not s["opted_out"]),
    ]
    bad = 0
    for name, reason, lang, turns, check in scenarios:
        ndr = tms.request("POST", "/v1/sandbox/ndr", json_body={"reason_code": reason, "language": lang, "customer_name": "Test User"})
        c, _ = agent.start(key, ndr)
        for t in turns:
            agent.handle(c["id"], t)
        ship = tms.shipment(ndr["awb"])
        ok = bool(check(ship))
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name:24} status={ship['status']} next={ship.get('next_attempt')} "
              f"pay={ship.get('payment_mode')} opted_out={ship.get('opted_out')} addr={ship.get('address')}")
        if not ok:
            print("      conversation:", [(m['sender'], m['text'][:70]) for m in agent.store.messages(c['id'])])
            print("      timeline:", ship.get("timeline"))
    print("\nALL PASS" if not bad else f"\n{bad} FAILED")

if __name__ == "__main__":
    main()