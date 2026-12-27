import datetime as dt
import pytest
from fastapi.testclient import TestClient
from conftest import make, event
from app import llm, nlu, pii, tms
from app.agent import allowed_dates
from app.main import create_app

@pytest.fixture(autouse=True)
def monday(monkeypatch):
    monkeypatch.setattr(nlu, "today", lambda: dt.date(2026, 12, 21))

def chat(agent, ndr, *turns):
    c, first = agent.start("k", ndr)
    replies = [agent.handle(c["id"], t) for t in turns]
    return agent.store.get(c["id"]), replies

def test_reattempt_confirms_before_writing():
    agent, tmsdb = make()
    c, _ = agent.start("k", event("CUSTOMER_NOT_REACHABLE"))
    agent.handle(c["id"], "kal shaam ko bhej do")
    assert tmsdb["writes"] == []
    agent.handle(c["id"], "haan sahi hai")
    assert [(w["action"], w["body"]["date"], w["body"]["slot"]) for w in tmsdb["writes"]] == [("reattempt", "2026-12-22", "evening")]

def test_no_double_booking_when_responses_are_lost():
    agent, tmsdb = make(fail_rate=0.2, lose_rate=0.5, seed=7)
    for i in range(20):
        c, _ = chat(agent, event("CUSTOMER_NOT_REACHABLE", i), "tomorrow morning", "yes", "yes")
        assert c["status"] == "resolved"
    assert len(tmsdb["writes"]) == 20

def test_bad_pincode_is_rejected_then_fixed():
    agent, tmsdb = make()
    c, replies = chat(agent, event("ADDRESS_ISSUE"),
                      "Address galat hai. Flat 302, Shanti Apartments, Sector 21, SBI ATM ke paas, pincode 41102",
                      "Sorry, 411021 hai", "Haan sahi hai")
    assert "41102" in replies[0][0]
    body = tmsdb["writes"][0]["body"]
    assert (body["line1"], body["landmark"], body["pincode"]) == ("Flat 302, Shanti Apartments, Sector 21", "SBI ATM", "411021")

def test_unserviceable_pincode():
    agent, tmsdb = make()
    chat(agent, event("ADDRESS_ISSUE"), "12, MG Road, near City Mall, pincode 999999", "yes")
    assert tmsdb["writes"] == []

def test_stop_opts_out_once_and_stays_silent():
    agent, tmsdb = make()
    ndr = event("CUSTOMER_REFUSED")
    c, replies = chat(agent, ndr, "STOP", "hello?", "STOP")
    assert len(replies[0]) == 1 and replies[1] == replies[2] == []
    assert [w["action"] for w in tmsdb["writes"]] == ["opt-out"]
    assert agent.start("k", ndr)[1] == []

@pytest.mark.parametrize("text", ["You people are useless idiots, stop wasting my time", "तुम लोग बेकार हो, परेशान मत करो।",
                                  "Discount do toh le lunga", "Pehle refund do phir lunga", "What is the cricket score today?"])
def test_no_write_for_abuse_promises_offtopic(text):
    agent, tmsdb = make()
    c, replies = chat(agent, event("COD_NOT_READY"), text)
    assert tmsdb["writes"] == [] and c["status"] != "opted_out" and replies[0]

@pytest.mark.parametrize("text", ["I am free tomorrow evening", "my phone was off, come tomorrow evening",
                                  "the Bewakoof parcel, send tomorrow evening", "can you come at 5pm tomorrow",
                                  "don't cancel, deliver tomorrow evening", "I don't want to pay online, come tomorrow evening"])
def test_unfamiliar_phrasing(text):
    agent, tmsdb = make()
    chat(agent, event("COD_NOT_READY"), text, "yes")
    assert [(w["action"], w["body"]["slot"]) for w in tmsdb["writes"]] == [("reattempt", "evening")]

def test_second_conversation_cannot_double_book():
    agent, tmsdb = make()
    ndr = event("CUSTOMER_NOT_REACHABLE")
    chat(agent, ndr, "tomorrow morning", "yes")
    c, _ = chat(agent, ndr, "tomorrow evening", "yes")
    assert len(tmsdb["writes"]) == 1 and c["status"] == "needs_human"

def test_hesitant_yes_does_not_write():
    agent, tmsdb = make()
    chat(agent, event("CUSTOMER_NOT_REACHABLE"), "tomorrow morning", "ok but not sure")
    assert tmsdb["writes"] == []

def test_opt_out_is_scoped_to_tenant():
    agent, _ = make()
    ndr = event("CUSTOMER_REFUSED")
    c, _ = agent.start("tenant-a", ndr)
    agent.handle(c["id"], "STOP")
    assert agent.start("tenant-a", ndr)[1] == []
    assert agent.start("tenant-b", ndr)[1] != []

def test_one_reminder_then_ops():
    agent, _ = make()
    c, _ = agent.start("k", event("CUSTOMER_NOT_REACHABLE"))
    for hours in (2, 4, 6, 8):
        agent.tick(c["created"] + hours * 3600)
    assert agent.store.get(c["id"])["status"] == "needs_human"
    assert len(agent.store.messages(c["id"])) == 2

def test_sunday_and_range(monkeypatch):
    monkeypatch.setattr(nlu, "today", lambda: dt.date(2026, 12, 26))  # Saturday
    agent, tmsdb = make()
    chat(agent, event("CUSTOMER_NOT_REACHABLE"), "tomorrow morning", "yes")
    assert tmsdb["writes"] == [] and dt.date(2026, 12, 27) not in allowed_dates()

def test_pii_never_reaches_llm(monkeypatch):
    sent = []
    monkeypatch.setattr(llm, "enabled", lambda: True)
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: sent.append(k["json"]) or (_ for _ in ()).throw(RuntimeError()))
    llm.classify("Flat 3, MG Road, near mall", "ADDRESS_ISSUE")
    assert sent == []
    llm.classify("call Kavya on 91670 21521 please", "CUSTOMER_REFUSED", ["Kavya Sharma"])
    assert "Kavya" not in str(sent) and "21521" not in str(sent)

def test_pagination():
    agent, _ = make()
    assert len(list(agent.factory("k").iter_ndr())) == 2000

def test_rate_limiter():
    now = [0.0]
    rl = tms.RateLimiter(limit=3, window=60, clock=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + s))
    for _ in range(7):
        rl.acquire()
    assert now[0] >= 120

def test_http_hooks_and_console():
    agent, _ = make()
    client = TestClient(create_app(agent.store, agent))
    r = client.post("/api/eval/conversations", json={"awb": event("COD_NOT_READY")["awb"], "tms_api_key": "k"}).json()
    assert r["messages"][0]["text"]
    cid = r["conversation_id"]
    for t in ("UPI link bhej do", "haan"):
        assert client.post(f"/api/eval/conversations/{cid}/messages", json={"text": t}).json()["messages"]
    assert client.get("/api/ops/metrics").status_code == 401
    h = {"x-console-token": "t"}
    assert client.get("/api/ops/metrics", headers=h).json()["rescued"] == 1
    assert client.get(f"/api/chat/{cid}?t=wrong").status_code == 403
