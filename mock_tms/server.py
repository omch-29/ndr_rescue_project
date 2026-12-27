"""Local stand-in built from the sandbox docs. Response shapes are assumptions.
Flakiness: fail_rate = 500 before acting; lose_rate = act, then answer 500 (lost response)."""
import json, random, time
from pathlib import Path
from fastapi import Body, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

DATA = Path(__file__).parent.parent / "data" / "ndr_events.jsonl"

def create_mock(fail_rate=0.0, lose_rate=0.0, seed=1, limit=0):
    app = FastAPI()
    events = [json.loads(l) for l in DATA.read_text().splitlines()]
    by_awb = {e["awb"]: e for e in events}
    state = {"writes": [], "seen": {}, "calls": []}
    rnd = random.Random(seed)
    app.state.mock = state

    @app.middleware("http")
    async def flaky(request: Request, call_next):
        if limit:
            now = time.time()
            state["calls"] = [t for t in state["calls"] if now - t < 60] + [now]
            if len(state["calls"]) > limit:
                return JSONResponse({"error": "rate"}, 429, {"Retry-After": "1"})
        if rnd.random() < fail_rate:
            return JSONResponse({"error": "boom"}, 500)
        response = await call_next(request)
        if request.method == "POST" and rnd.random() < lose_rate:
            return JSONResponse({"error": "lost"}, 500)
        return response

    @app.get("/v1/ndr")
    def ndr(page: int = 1, per_page: int = 50, awb: str = "", status: str = "open"):
        if awb:
            return {"items": [by_awb[awb]] if awb in by_awb else [], "next_page": None}
        chunk = events[(page - 1) * per_page: page * per_page]
        return {"items": chunk, "next_page": page + 1 if page * per_page < len(events) else None}

    @app.get("/v1/pincodes/{pin}")
    def pin(pin: str):
        return {"pincode": pin, "serviceable": len(pin) == 6 and pin != "999999"}

    @app.get("/v1/shipments/{awb}")
    def shipment(awb: str):
        return {"awb": awb, "timeline": [w for w in state["writes"] if w["awb"] == awb]}

    @app.post("/v1/shipments/{awb}/{action}")
    def write(awb: str, action: str, body: dict = Body(default={}), idempotency_key: str = Header("")):
        if awb not in by_awb:
            raise HTTPException(404)
        if action == "address" and body.get("pincode") == "999999":
            raise HTTPException(422, "pincode not serviceable")
        if idempotency_key and idempotency_key in state["seen"]:
            return state["seen"][idempotency_key]
        state["writes"].append({"awb": awb, "action": action, "body": body})
        result = {"ok": True}
        if idempotency_key:
            state["seen"][idempotency_key] = result
        return result

    return app

app = create_mock()
