import asyncio, contextlib, secrets, statistics
from pathlib import Path
from fastapi import Body, Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from . import config, llm
from .agent import Agent
from .store import Store
from .tms import TMSError, records

STATIC = Path(__file__).parent / "static"
log = llm.pii.get_logger()

def create_app(store=None, agent=None):
    store = store or Store()
    agent = agent or Agent(store)

    def poll_once():
        if not config.TMS_API_KEY:
            return 0
        started = 0
        for ndr in agent.client(next(iter(agent.keys))).iter_ndr("open"):
            if started >= config.POLL_MAX_NEW:
                break
            if agent.ingest(config.TMS_API_KEY, ndr):
                started += 1
        return started

    async def loop():
        elapsed = 0
        while True:
            await asyncio.sleep(30)
            elapsed += 30
            try:
                await asyncio.to_thread(agent.tick)
                if config.POLL_SECONDS and elapsed >= config.POLL_SECONDS:
                    elapsed = 0
                    await asyncio.to_thread(poll_once)
            except Exception as e:
                log.error("background job failed: %s", type(e).__name__)

    @contextlib.asynccontextmanager
    async def lifespan(_):
        task = asyncio.create_task(loop())
        yield
        task.cancel()

    app = FastAPI(title="NDR Rescue", lifespan=lifespan)

    def ops(x_console_token: str = Header("")):
        if not config.CONSOLE_TOKEN or not secrets.compare_digest(x_console_token.encode(), config.CONSOLE_TOKEN.encode()):
            raise HTTPException(401, "console token required")

    def conv(cid):
        c = store.get(cid)
        if not c:
            raise HTTPException(404, "unknown conversation")
        return c

    def public(c):
        return {k: c[k] for k in ("id", "awb", "brand", "reason", "lang", "status", "outcome", "human",
                                  "created", "resolved", "token")}

    @app.get("/health")
    def health():
        return {"ok": True, "eval_hooks": config.ENABLE_EVAL_HOOKS, "llm": llm.enabled()}

    @app.get("/")
    def root():
        return RedirectResponse("/console")

    @app.get("/console")
    def console():
        return FileResponse(STATIC / "console.html")

    @app.get("/chat/{cid}")
    def chat_page(cid: str):
        return FileResponse(STATIC / "chat.html")

    # ---- customer channel (protected by the per-conversation link token) ----
    def customer(cid, token):
        c = conv(cid)
        if not secrets.compare_digest(token.encode(), c["token"].encode()):
            raise HTTPException(403, "bad link")
        return c

    @app.get("/api/chat/{cid}")
    def chat_read(cid: str, t: str = ""):
        customer(cid, t)
        return {"messages": store.messages(cid)}

    @app.post("/api/chat/{cid}")
    def chat_send(cid: str, t: str = "", body: dict = Body(...)):
        customer(cid, t)
        return {"messages": [{"text": x} for x in agent.handle(cid, str(body.get("text", "")))]}

    # ---- TMS webhook (only the AWB is trusted; details are re-read from the TMS) ----
    @app.post("/api/webhooks/tms")
    def webhook(body: dict = Body(...)):
        if not config.TMS_API_KEY:
            raise HTTPException(503, "TMS_API_KEY not set")
        ref = body.get("data") or body.get("ndr") or body
        awb = str(ref.get("awb", ""))
        if not awb.isalnum():
            raise HTTPException(400, "awb required")
        try:
            ndr = agent.factory(config.TMS_API_KEY).ndr_for(awb)
        except TMSError as e:
            raise HTTPException(404 if e.status == 404 else 502, "could not read NDR")
        return {"started": bool(agent.ingest(config.TMS_API_KEY, ndr))}

    # ---- ops console ----
    @app.get("/api/ops/conversations", dependencies=[Depends(ops)])
    def listing(status: str = "", reason: str = "", lang: str = "", brand: str = "", q: str = ""):
        rows = [c for c in store.all()
                if (not status or c["status"] == status) and (not reason or c["reason"] == reason)
                and (not lang or c["lang"] == lang) and (not brand or c["brand"] == brand)
                and (not q or q.lower() in c["awb"].lower())]
        return {"conversations": [public(c) for c in rows[:300]]}

    @app.get("/api/ops/conversations/{cid}", dependencies=[Depends(ops)])
    def detail(cid: str):
        c = conv(cid)
        return {**public(c), "messages": store.messages(cid), "timeline": store.timeline(c["tenant"], c["awb"])}

    @app.post("/api/ops/conversations/{cid}/takeover", dependencies=[Depends(ops)])
    def takeover(cid: str, body: dict = Body(...)):
        conv(cid)
        agent.takeover(cid, bool(body.get("on")))
        return {"ok": True}

    @app.post("/api/ops/conversations/{cid}/messages", dependencies=[Depends(ops)])
    def ops_send(cid: str, body: dict = Body(...)):
        conv(cid)
        try:
            agent.human_send(cid, str(body.get("text", ""))[:1000])
        except PermissionError as e:
            raise HTTPException(409, str(e))
        return {"ok": True}

    @app.post("/api/ops/poll", dependencies=[Depends(ops)])
    def poll():
        try:
            return {"started": poll_once()}
        except TMSError as e:
            raise HTTPException(502, str(e))

    @app.get("/api/ops/metrics", dependencies=[Depends(ops)])
    def metrics():
        rows = store.all()
        contacted = [c for c in rows if c["status"] != "opted_out" or c["replied"]]
        resolved = [c for c in contacted if c["status"] == "resolved"]
        rescued = [c for c in resolved if c["outcome"] in ("reattempt", "address_update", "prepaid")]
        cost = llm.usage["tokens"] / 1000 * config.LLM_INR_PER_1K_TOKENS + len(contacted) * config.CHAT_INR_PER_CONVERSATION
        times = [(c["resolved"] - c["created"]) / 60 for c in resolved]
        return {"contacted": len(contacted), "replied": sum(1 for c in contacted if c["replied"]),
                "resolved": len(resolved), "rescued": len(rescued),
                "rescued_pct": round(100 * len(rescued) / len(contacted), 1) if contacted else 0,
                "median_minutes_to_resolve": round(statistics.median(times), 1) if times else None,
                "needs_human": sum(1 for c in rows if c["status"] == "needs_human"),
                "est_cost_inr": round(cost, 2),
                "est_cost_per_rescued_inr": round(cost / len(rescued), 2) if rescued else None}

    # ---- automated test hooks ----
    if config.ENABLE_EVAL_HOOKS:
        @app.post("/api/eval/conversations")
        def eval_start(body: dict = Body(...)):
            awb, key = str(body.get("awb", "")), str(body.get("tms_api_key", ""))
            if not awb.isalnum() or not key:
                raise HTTPException(400, "awb and tms_api_key required")
            try:
                ndr = agent.factory(key).ndr_for(awb)
            except TMSError as e:
                raise HTTPException(404 if e.status == 404 else 502, f"TMS: {e}")
            c, out = agent.start(key, ndr)
            return {"conversation_id": c["id"], "messages": [{"text": x} for x in out]}

        @app.post("/api/eval/conversations/{cid}/messages")
        def eval_message(cid: str, body: dict = Body(...)):
            conv(cid)
            return {"messages": [{"text": x} for x in agent.handle(cid, str(body.get("text", "")))]}

    return app

app = create_app()
